from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
import logging

from src.infrastructure.database import GreetingQueue, Greeting, Resume, Setting, Job


AUTO_CHAT_CONFIG_KEY = "auto_chat_config"

DEFAULT_AUTO_CHAT_CONFIG = {
    "enabled": False,
    "chat_goal": "了解候选人求职意向，引导候选人确认面试时间或进一步沟通",
    "prompt_template": "",
    "test_user_ids": [],
}


class GreetingQueueService:
    def __init__(self, db: Session):
        self.db = db

    def add_to_queue(self, items: List[dict]) -> Dict[str, Any]:
        added = 0
        skipped = 0
        for item in items:
            encrypt_user_id = item.get("encrypt_user_id", "")
            job_id = item.get("job_id", "")
            if not encrypt_user_id or not job_id:
                skipped += 1
                continue
            greeted_resume = self.db.query(Resume).filter(
                Resume.encrypt_user_id == encrypt_user_id,
                Resume.job_id == job_id,
                Resume.greeted == True,
            ).first()
            if greeted_resume:
                skipped += 1
                continue
            existing = self.db.query(GreetingQueue).filter(
                GreetingQueue.encrypt_user_id == encrypt_user_id,
                GreetingQueue.job_id == job_id,
                GreetingQueue.status.in_(["pending", "sending", "success"]),
            ).first()
            if existing:
                skipped += 1
                continue
            row = GreetingQueue(
                encrypt_user_id=encrypt_user_id,
                user_name=item.get("user_name", ""),
                job_id=job_id,
                job_name=item.get("job_name", ""),
                message=item.get("message", ""),
            )
            self.db.add(row)
            added += 1
        self.db.commit()
        return {"added": added, "skipped": skipped}

    def get_queue(
        self,
        status: Optional[str] = None,
        job_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        query = self.db.query(GreetingQueue)
        if status:
            query = query.filter(GreetingQueue.status == status)
        if job_id:
            query = query.filter(GreetingQueue.job_id == job_id)
        total = query.count()
        status_counts = {}
        for s in ["pending", "sending", "success", "failed"]:
            status_counts[s] = self.db.query(func.count(GreetingQueue.id)).filter(
                GreetingQueue.status == s
            ).scalar() or 0
        items = query.order_by(GreetingQueue.created_at.desc()).offset(
            (page - 1) * page_size
        ).limit(page_size).all()
        return {
            "items": [self._to_dict(q) for q in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size if page_size > 0 else 0,
            "status_counts": status_counts,
        }

    def delete_queue_item(self, item_id: int) -> bool:
        q = self.db.query(GreetingQueue).filter(GreetingQueue.id == item_id).first()
        if q:
            self.db.delete(q)
            self.db.commit()
            return True
        return False

    def clear_queue(self, status: Optional[str] = None) -> int:
        query = self.db.query(GreetingQueue)
        if status:
            query = query.filter(GreetingQueue.status == status)
        count = query.count()
        query.delete(synchronize_session=False)
        self.db.commit()
        return count

    def get_pending(self, limit: int = 50) -> List[dict]:
        rows = self.db.query(GreetingQueue).filter(
            GreetingQueue.status == "pending"
        ).order_by(GreetingQueue.created_at.asc()).limit(limit).all()
        for row in rows:
            row.status = "sending"
        self.db.commit()
        return [self._to_dict(q) for q in rows]

    def report_result(self, item_id: int, success: bool, error_msg: str = "") -> bool:
        q = self.db.query(GreetingQueue).filter(GreetingQueue.id == item_id).first()
        if not q:
            return False
        q.status = "success" if success else "failed"
        q.error_msg = error_msg or ""
        q.greeting_time = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
        q.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if success:
            g = Greeting(
                encrypt_user_id=q.encrypt_user_id,
                user_name=q.user_name,
                job_id=q.job_id,
                job_name=q.job_name,
                message=q.message,
                status="success",
                greeting_time=q.greeting_time,
            )
            self.db.add(g)
            resume = self.db.query(Resume).filter(
                Resume.encrypt_user_id == q.encrypt_user_id,
                Resume.job_id == q.job_id,
            ).first()
            if resume:
                resume.greeted = True
                resume.greeting_time = q.greeting_time
        self.db.commit()
        return True

    def get_greeting_templates(self) -> dict:
        setting = self.db.query(Setting).filter(Setting.key == "greeting_templates").first()
        return setting.value if setting else {"default": "", "by_job": {}}

    def save_greeting_templates(self, templates: dict) -> dict:
        setting = self.db.query(Setting).filter(Setting.key == "greeting_templates").first()
        if setting:
            setting.value = templates
        else:
            setting = Setting(key="greeting_templates", value=templates)
            self.db.add(setting)
        self.db.commit()
        return templates

    def get_auto_chat_config(self) -> dict:
        setting = self.db.query(Setting).filter(Setting.key == AUTO_CHAT_CONFIG_KEY).first()
        if setting and setting.value:
            return {**DEFAULT_AUTO_CHAT_CONFIG, **setting.value}
        return dict(DEFAULT_AUTO_CHAT_CONFIG)

    def save_auto_chat_config(self, data: dict) -> dict:
        config = {**DEFAULT_AUTO_CHAT_CONFIG, **data}
        setting = self.db.query(Setting).filter(Setting.key == AUTO_CHAT_CONFIG_KEY).first()
        if setting:
            setting.value = config
        else:
            setting = Setting(key=AUTO_CHAT_CONFIG_KEY, value=config)
            self.db.add(setting)
        self.db.commit()
        return config

    def auto_chat_generate(self, encrypt_user_id: str, chat_history: list) -> dict:
        logger = logging.getLogger('jobfilter.auto_chat')

        config = self.get_auto_chat_config()
        ai_config = self._get_ai_config()
        if not ai_config or not ai_config.get("api_key"):
            return {"success": False, "error": "AI未配置，请在系统设置中配置API Key"}

        resume = self.db.query(Resume).filter(
            Resume.encrypt_user_id == encrypt_user_id
        ).first()

        job_name = ""
        job_desc = ""
        user_name = ""
        degree = ""
        work_year = ""
        recent_company = ""
        recent_position = ""
        skills = ""
        job_id = ""
        hr_name = ""
        company = ""

        if resume:
            raw = resume.raw_data or {}
            base = raw.get("baseInfo", {})
            recent = raw.get("recentWorkInfo", {})
            user_name = base.get("userName", "")
            degree = base.get("topDegreeStr", "")
            work_year = base.get("workYearStr", "") or str(base.get("workYear", ""))
            recent_company = recent.get("recentCompany", "")
            recent_position = recent.get("recentPosition", "")
            skill_list = raw.get("labelSkillList") or raw.get("skills") or []
            skills = ", ".join(skill_list[:10])
            job_id = resume.job_id or ""

            if job_id:
                job_row = self.db.query(Job).filter(Job.job_id == job_id).first()
                if job_row:
                    job_name = job_row.job_name or ""
                    job_desc = job_row.job_info or ""
                    company = job_row.co_name or ""
                    if job_row.raw_data:
                        rd = job_row.raw_data if isinstance(job_row.raw_data, dict) else {}
                        hr_info = rd.get("hrInfo", {})
                        if isinstance(hr_info, dict):
                            hr_name = hr_info.get("hrName", "")

        chat_goal = config.get("chat_goal", "")
        template = config.get("prompt_template", "")

        history_lines = []
        for msg in (chat_history or []):
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user":
                history_lines.append(f"[HR]: {content}")
            elif role == "assistant":
                history_lines.append(f"[候选人]: {content}")
            else:
                history_lines.append(f"[{role}]: {content}")
        chat_history_text = "\n".join(history_lines) if history_lines else "（暂无聊天记录）"

        if template:
            try:
                prompt = template.format(
                    chat_goal=chat_goal,
                    job_name=job_name,
                    job_desc=job_desc[:500],
                    user_name=user_name or "候选人",
                    degree=degree or "未知",
                    work_year=work_year or "未知",
                    recent_company=recent_company or "未知",
                    recent_position=recent_position or "未知",
                    skills=skills or "未知",
                    chat_history=chat_history_text,
                    hr_name=hr_name or "招聘经理",
                    company=company or "我们公司",
                )
            except KeyError:
                prompt = template
        else:
            prompt = f"聊天目标: {chat_goal}\n\n岗位: {job_name}\n候选人: {user_name}\n\n聊天记录:\n{chat_history_text}\n\n请生成下一条回复（50字以内）:"

        try:
            from src.services.ai_scoring.model_adapter import ModelAdapter
            adapter = ModelAdapter(ai_config)
            response = adapter.call_model(prompt, temperature=0.7, max_tokens=200)
            reply = response.strip() if response else ""
            return {"success": True, "reply": reply, "prompt_preview": prompt}
        except Exception as e:
            logger.error(f"Auto chat generate failed: {e}")
            return {"success": False, "error": str(e)}

    def auto_chat_optimize_prompt(self, chat_goal: str) -> dict:
        logger = logging.getLogger('jobfilter.auto_chat')

        ai_config = self._get_ai_config()
        if not ai_config or not ai_config.get("api_key"):
            return {"success": False, "error": "AI未配置，请在系统设置中配置API Key"}

        current_template = self.get_auto_chat_config().get("prompt_template", "")

        meta_prompt = (
            "你是一位AI提示词工程师。请优化以下自动聊天的系统提示词模板。\n"
            "\n"
            "## 聊天目标\n"
            + chat_goal + "\n"
            + "\n"
            + "## 当前提示词模板\n"
            + current_template + "\n"
            + "\n"
            + "## 模板变量说明\n"
            "模板会在运行时通过 .format() 注入以下变量（用花括号包围），你必须保持所有占位符不变：\n"
            "- {chat_goal}: 聊天目标\n"
            "- {hr_name}: HR姓名\n"
            "- {company}: 公司名称\n"
            "- {job_name}: 招聘岗位名称\n"
            "- {job_desc}: 岗位描述\n"
            "- {user_name}: 候选人姓名\n"
            "- {degree}: 学历\n"
            "- {work_year}: 工作年限\n"
            "- {recent_company}: 最近公司\n"
            "- {recent_position}: 最近职位\n"
            "- {skills}: 技能列表\n"
            "- {chat_history}: 历史聊天记录（格式: [HR]: xxx / [候选人]: xxx，可能为\u201c暂无聊天记录\u201d）\n"
            "\n"
            "## 优化要求\n"
            "请基于「当前提示词模板」进行通用性优化，不针对特定候选人或岗位，重点优化以下方面：\n"
            "\n"
            "1. 根据聊天目标，细化对话策略的具体步骤和话术引导方向\n"
            "2. 明确AI扮演的角色身份（真实HR），确保自报家门时使用{hr_name}和{company}变量\n"
            "3. 充分利用{chat_history}历史聊天记录：根据对话进展阶段（初次接触/深入沟通/邀约面试/异议处理）调整回复策略\n"
            "4. 增加边界条件：如何应对候选人反问薪资、工作地点、具体要求、拒绝、已找到工作等常见情况\n"
            "5. 确保回复风格像真人微信聊天（30-60字，口语化，不用书面语），不要像AI\n"
            "6. 保持所有花括号占位符不变\n"
            "\n"
            "只输出优化后的完整提示词模板，不要输出任何解释或分析。"
        )

        try:
            from src.services.ai_scoring.model_adapter import ModelAdapter
            adapter = ModelAdapter(ai_config)
            response = adapter.call_model(meta_prompt, temperature=0.5, max_tokens=2000)
            optimized = response.strip() if response else ""
            if optimized.startswith("```"):
                optimized = optimized.split("\n", 1)[-1]
            if optimized.endswith("```"):
                optimized = optimized.rsplit("```", 1)[0]
            return {"success": True, "prompt_template": optimized.strip()}
        except Exception as e:
            logger.error(f"Auto chat optimize prompt failed: {e}")
            return {"success": False, "error": str(e)}

    def _get_ai_config(self) -> dict:
        ai_setting = self.db.query(Setting).filter(Setting.key == "ai_config").first()
        if ai_setting and ai_setting.value and ai_setting.value.get("api_key"):
            return ai_setting.value
        scoring_setting = self.db.query(Setting).filter(Setting.key == "scoring_rules").first()
        if scoring_setting and scoring_setting.value:
            return scoring_setting.value.get("ai_config", {})
        return {}

    @staticmethod
    def _to_dict(q: GreetingQueue) -> dict:
        return {
            "id": q.id,
            "encrypt_user_id": q.encrypt_user_id,
            "user_name": q.user_name,
            "job_id": q.job_id,
            "job_name": q.job_name,
            "message": q.message,
            "status": q.status,
            "error_msg": q.error_msg or "",
            "greeting_time": q.greeting_time,
            "created_at": q.created_at.isoformat() if q.created_at else None,
        }
