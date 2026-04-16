from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from datetime import datetime, timezone, timedelta

from src.infrastructure.database import Resume, Job
from src.services.scoring_service import score_resume, _load_rules
from src.services.resume_parser import parse_resume


class ResumeService:
    def __init__(self, db: Session):
        self.db = db

    def _resolve_resume_data(self, data: dict) -> dict:
        if 'baseInfo' in data:
            parsed = parse_resume(data)
            parsed['job_id'] = data.get('job_id', '')
            parsed['job_name'] = data.get('job_name', '')
            parsed['source'] = data.get('source', 'recommend')
            parsed['page_no'] = data.get('page_no', 1)
            return parsed
        return data

    def get_resumes(
        self,
        page: int = 1,
        page_size: int = 20,
        job_id: Optional[str] = None,
        grade: Optional[str] = None,
        grade_source: str = "system",
        keyword: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        active_type: Optional[str] = None,
        created_after: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        query = self.db.query(Resume)
        if job_id:
            query = query.filter(Resume.job_id == job_id)
        if grade:
            if grade_source == "ai":
                query = query.filter(Resume.ai_score["grade"].as_string() == grade)
            else:
                query = query.filter(Resume.score["grade"].as_string() == grade)
        if keyword:
            kw = f"%{keyword}%"
            query = query.filter(
                or_(
                    Resume.user_name.ilike(kw),
                    Resume.recent_position.ilike(kw),
                    Resume.recent_company.ilike(kw),
                    Resume.major.ilike(kw),
                )
            )
        if active_type:
            query = query.filter(Resume.active_type == active_type)
        if created_after:
            query = query.filter(Resume.created_at >= created_after)
        total = query.count()
        if sort_by == "total_score":
            order_expr = Resume.score["total_score"].as_float()
            if sort_order == "desc":
                order_expr = order_expr.desc()
            else:
                order_expr = order_expr.asc()
            items = query.order_by(order_expr).offset((page - 1) * page_size).limit(page_size).all()
        elif sort_by == "ai_total_score":
            order_expr = Resume.ai_score["total_score"].as_float()
            if sort_order == "desc":
                order_expr = order_expr.desc()
            else:
                order_expr = order_expr.asc()
            items = query.order_by(order_expr).offset((page - 1) * page_size).limit(page_size).all()
        else:
            order_col = getattr(Resume, sort_by, Resume.created_at)
            if sort_order == "desc":
                order_col = order_col.desc()
            else:
                order_col = order_col.asc()
            items = query.order_by(order_col).offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [self._to_dict(r) for r in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size if page_size > 0 else 0,
        }

    def get_resume(self, resume_id: int) -> Optional[Dict[str, Any]]:
        r = self.db.query(Resume).filter(Resume.id == resume_id).first()
        return self._to_dict(r) if r else None

    def _score_resume_record(self, r: Resume):
        if not r.raw_data:
            return
        job_row = self.db.query(Job).filter(Job.job_id == r.job_id).first()
        if not job_row:
            return
        job_raw = job_row.raw_data or {}
        if not job_row.raw_data:
            return
        if not job_raw.get('func_type') and job_row.func_code:
            job_raw = dict(job_raw)
            job_raw['func_type'] = [{'code': str(job_row.func_code), 'value': job_row.func_type or ''}]
        rules = _load_rules(self.db)
        mandatory_rule = self._get_mandatory_rule(r.job_id)
        r.score = score_resume(r.raw_data, job_raw, rules, mandatory_rule)

    def _get_mandatory_rule(self, job_id: str) -> dict:
        from src.infrastructure.database import Setting
        try:
            mr_setting = self.db.query(Setting).filter(Setting.key == "mandatory_rules").first()
            if mr_setting and mr_setting.value:
                job_mr = mr_setting.value.get(job_id, {})
                if job_mr.get('enabled', False):
                    return job_mr
        except Exception:
            pass
        return {}

    def create_resume(self, resume_data: dict) -> Dict[str, Any]:
        resolved = self._resolve_resume_data(resume_data)
        encrypt_user_id = resolved.get('encrypt_user_id', '')
        existing = (
            self.db.query(Resume)
            .filter(Resume.encrypt_user_id == encrypt_user_id)
            .first()
        )
        if existing:
            for k, v in resolved.items():
                if hasattr(existing, k):
                    setattr(existing, k, v)
            existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            self._score_resume_record(existing)
            self.db.commit()
            self.db.refresh(existing)
            return self._to_dict(existing)
        r = Resume(**{k: v for k, v in resolved.items() if hasattr(Resume, k)})
        r.created_at = datetime.now(timezone.utc).replace(tzinfo=None)
        r.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if not r.score and r.raw_data:
            self._score_resume_record(r)
        self.db.add(r)
        self.db.commit()
        self.db.refresh(r)
        return self._to_dict(r)

    def batch_create_resumes(self, resumes_list: List[dict]) -> Dict[str, Any]:
        created = 0
        updated = 0
        for data in resumes_list:
            resolved = self._resolve_resume_data(data)
            encrypt_user_id = resolved.get('encrypt_user_id', '')
            existing = (
                self.db.query(Resume)
                .filter(Resume.encrypt_user_id == encrypt_user_id)
                .first()
            )
            if existing:
                for k, v in resolved.items():
                    if hasattr(existing, k):
                        setattr(existing, k, v)
                existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
                self._score_resume_record(existing)
                updated += 1
            else:
                r = Resume(**{k: v for k, v in resolved.items() if hasattr(Resume, k)})
                r.created_at = datetime.now(timezone.utc).replace(tzinfo=None)
                r.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
                if not r.score and r.raw_data:
                    self._score_resume_record(r)
                self.db.add(r)
                created += 1
        self.db.commit()
        return {"created": created, "updated": updated, "total": created + updated}

    def delete_resume(self, resume_id: int) -> bool:
        r = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if r:
            self.db.delete(r)
            self.db.commit()
            return True
        return False

    def recalculate_score(self, resume_id: int) -> Optional[Dict[str, Any]]:
        r = self.db.query(Resume).filter(Resume.id == resume_id).first()
        if not r or not r.raw_data:
            return None
        self._score_resume_record(r)
        self.db.commit()
        self.db.refresh(r)
        return self._to_dict(r)

    def re_score_all(self, job_id: str = None) -> int:
        from src.services.scoring_service import re_score_resumes
        return re_score_resumes(self.db, job_id)

    def get_resume_stats(self) -> Dict[str, Any]:
        total = self.db.query(func.count(Resume.id)).scalar() or 0
        grade_dist = {}
        rows = self.db.query(Resume.score["grade"].as_string(), func.count(Resume.id)).group_by(
            Resume.score["grade"].as_string()
        ).all()
        for grade, count in rows:
            if grade:
                grade_dist[grade] = count
        return {"total": total, "grade_distribution": grade_dist}

    @staticmethod
    def _to_dict(r: Resume) -> dict:
        return {
            "id": r.id,
            "encrypt_user_id": r.encrypt_user_id,
            "user_name": r.user_name,
            "sex": r.sex,
            "age": r.age,
            "work_year": r.work_year,
            "degree": r.degree,
            "school": r.school,
            "major": r.major,
            "area": r.area,
            "expect_area": r.expect_area,
            "expect_func": r.expect_func,
            "expect_salary": r.expect_salary,
            "recent_company": r.recent_company,
            "recent_position": r.recent_position,
            "recent_industry": r.recent_industry,
            "skills": r.skills or [],
            "labels": r.labels or [],
            "is_active": r.is_active,
            "work_experience": r.work_experience or [],
            "education": r.education or [],
            "sex_str": r.sex_str,
            "pic_url": r.pic_url,
            "active_type": r.active_type,
            "expect_salary_min": r.expect_salary_min,
            "expect_salary_max": r.expect_salary_max,
            "expect_area_code": r.expect_area_code,
            "expect_func_code": r.expect_func_code,
            "top_school": r.top_school,
            "graduate_year": r.graduate_year,
            "raw_data": r.raw_data or {},
            "job_id": r.job_id,
            "job_name": r.job_name,
            "source": r.source,
            "page_no": r.page_no,
            "score": r.score or {},
            "ai_score": r.ai_score or {},
            "greeted": r.greeted,
            "greeting_time": r.greeting_time,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
