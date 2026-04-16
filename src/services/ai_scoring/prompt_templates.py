import logging
from typing import Dict, Any


class PromptTemplates:

    def __init__(self, custom_prompts: dict = None):
        self.logger = logging.getLogger('jobfilter.ai.prompts')
        self.prompt_config = custom_prompts or None

    @staticmethod
    def _get_skills(resume: Dict) -> list:
        return resume.get('labelSkillList') or resume.get('skills') or []

    @staticmethod
    def _get_labels(resume: Dict) -> list:
        return resume.get('labelList') or resume.get('labels') or []

    @staticmethod
    def _get_new_skills(resume: Dict) -> list:
        return resume.get('labelNewSkillList') or []

    def get_prompt(self, dimension: str, resume: Dict[str, Any],
                   job_data: Dict[str, Any], max_score: int,
                   mandatory_rule: Dict = None) -> str:
        if self.prompt_config and dimension in self.prompt_config.get('prompts', {}):
            return self._format_from_config(dimension, resume, job_data, max_score)

        if dimension == 'job_title':
            return self._format_job_title_prompt(resume, job_data, max_score, mandatory_rule)
        elif dimension == 'work_experience':
            return self._format_work_experience_prompt(resume, job_data, max_score, mandatory_rule)
        elif dimension == 'hard_skills':
            return self._format_hard_skills_prompt(resume, job_data, max_score, mandatory_rule)
        else:
            self.logger.warning(f"Unknown dimension: {dimension}, using generic template")
            return self._format_generic_prompt(dimension, resume, job_data, max_score)

    def _format_from_config(self, dimension: str, resume: Dict,
                           job_data: Dict, max_score: int) -> str:
        template = self.prompt_config['prompts'][dimension]['template']
        data = self._prepare_variables(dimension, resume, job_data, max_score)
        try:
            return template.format(**data)
        except KeyError as e:
            self.logger.error(f"Template variable substitution failed: {e}, using hardcoded")
            if dimension == 'job_title':
                return self._format_job_title_prompt(resume, job_data, max_score)
            elif dimension == 'work_experience':
                return self._format_work_experience_prompt(resume, job_data, max_score)
            elif dimension == 'hard_skills':
                return self._format_hard_skills_prompt(resume, job_data, max_score)
            else:
                return template

    def _prepare_variables(self, dimension: str, resume: Dict,
                          job_data: Dict, max_score: int) -> Dict[str, Any]:
        data = {'max_score': max_score}

        if dimension == 'job_title':
            job_name = job_data.get('job_name', '未知')
            func_type = job_data.get('func_type', [])
            job_code = func_type[0].get('code', '') if isinstance(func_type, list) and len(func_type) > 0 and isinstance(func_type[0], dict) else ''
            job_desc = job_data.get('job_info', '')[:500]
            job_requirements = job_data.get('job_keywords', '')
            if isinstance(job_requirements, list):
                job_requirements = ', '.join(job_requirements)

            base_info = resume.get('baseInfo', {})
            expect_info = resume.get('resumeExpectInfo', {})
            recent_work = resume.get('recentWorkInfo', {})
            expect_position = expect_info.get('expectWorkFuncStr', '')
            recent_position = recent_work.get('recentPosition', '')
            work_history = self._format_work_history(resume)
            skills = ', '.join(self._get_skills(resume)[:10])

            data.update({
                'job_name': job_name,
                'job_code': job_code,
                'job_desc': job_desc,
                'job_requirements': job_requirements,
                'expect_position': expect_position,
                'recent_position': recent_position,
                'work_history': work_history,
                'skills': skills,
                'high_score': max_score * 0.9,
                'mid_high_score': max_score * 0.7,
                'mid_score': max_score * 0.5,
                'low_score': max_score * 0.3
            })

        elif dimension == 'work_experience':
            job_name = job_data.get('job_name', '未知')
            work_year_raw = job_data.get('work_year', {})
            work_year_req = work_year_raw.get('value', '无要求') if isinstance(work_year_raw, dict) else str(work_year_raw)
            job_desc = job_data.get('job_info', '')
            work_history = self._format_work_history_detailed(resume)

            data.update({
                'job_name': job_name,
                'work_year_req': work_year_req,
                'job_desc': job_desc,
                'work_history': work_history,
                'max_score': max_score,
                'work_exp_max': max_score * 0.35,
                'project_max': max_score * 0.3,
                'high_score': max_score * 0.9,
                'mid_high_score': max_score * 0.7,
                'mid_score': max_score * 0.5,
                'low_score': max_score * 0.3
            })

        elif dimension == 'hard_skills':
            job_name = job_data.get('job_name', '未知')
            job_keywords = job_data.get('job_keywords', '')
            if isinstance(job_keywords, list):
                job_keywords = ', '.join(job_keywords)
            job_desc = job_data.get('job_info', '')

            skills = self._get_skills(resume)
            label_list = self._get_labels(resume)
            new_skills = self._get_new_skills(resume)
            all_skills = skills + new_skills
            skills_str = ', '.join(all_skills[:15]) if all_skills else '无'
            certificates = self._extract_certificates(resume)

            data.update({
                'job_name': job_name,
                'job_keywords': job_keywords,
                'job_desc': job_desc,
                'skills': skills_str,
                'certificates': certificates if certificates else '无',
                'labels': ', '.join(label_list[:10]),
                'max_score': max_score,
                'skill_match_max': max_score * 0.75,
                'skill_depth_max': max_score * 0.25,
                'high_score': max_score * 0.9,
                'mid_high_score': max_score * 0.7,
                'mid_score': max_score * 0.5,
                'low_score': max_score * 0.3
            })

        return data

    def _format_job_title_prompt(self, resume: Dict, job_data: Dict, max_score: int, mandatory_rule: Dict = None) -> str:
        job_name = job_data.get('job_name', '未知')
        func_type = job_data.get('func_type', [])
        job_code = func_type[0].get('code', '') if isinstance(func_type, list) and len(func_type) > 0 and isinstance(func_type[0], dict) else ''
        job_desc = job_data.get('job_info', '')
        job_requirements = job_data.get('job_keywords', '')
        if isinstance(job_requirements, list):
            job_requirements = ', '.join(job_requirements)

        base_info = resume.get('baseInfo', {})
        expect_info = resume.get('resumeExpectInfo', {})
        recent_work = resume.get('recentWorkInfo', {})
        expect_position = expect_info.get('expectWorkFuncStr', '')
        recent_position = recent_work.get('recentPosition', '')
        work_history = self._format_work_history(resume)
        skills = ', '.join(self._get_skills(resume)[:10])

        prompt = f"""你是一位专业的招聘专家。请深度评估候选人简历与岗位的匹配度。

## 岗位信息
- 职位名称: {job_name}
- 职能编码: {job_code}
- 职位描述: {job_desc[:500]}
- 关键要求: {job_requirements}
{self._build_mandatory_section(mandatory_rule)}
## 候选人简历
- 期望职位: {expect_position}
- 最近职位: {recent_position}
- 工作经历: {work_history}
- 技能标签: {skills}

## 评估要求
请从以下维度评分（满分{max_score}分）：
1. 职位匹配度（0-{max_score}分）：候选人类别是否与岗位匹配，考虑职业发展路径的连贯性
2. 经验相关性（0-{max_score}分）：工作经历与岗位的关联度，行业背景是否匹配
3. 技能匹配度（0-{max_score}分）：核心技能是否满足JD要求，技术栈是否匹配

## 评分标准
- {max_score * 0.9:.0f}-{max_score}分：高度匹配，期望职位或最近职位与JD完全一致，经验丰富
- {max_score * 0.7:.0f}-{int(max_score * 0.9)}分：较好匹配，职位类别相关，经验较为丰富
- {max_score * 0.5:.0f}-{int(max_score * 0.7)}分：基本匹配，有一定关联性
- {max_score * 0.3:.0f}-{int(max_score * 0.5)}分：部分匹配，需要进一步评估
- 0-{int(max_score * 0.3)}分：不匹配

请返回JSON格式：
{{
  "score": 数字（0-{max_score}）,
  "analysis": "评分理由（中文，50字以内）",
  "strengths": ["优势1", "优势2"],
  "weaknesses": ["不足1", "不足2"]
}}"""

        return prompt

    def _format_work_experience_prompt(self, resume: Dict, job_data: Dict, max_score: int, mandatory_rule: Dict = None) -> str:
        job_name = job_data.get('job_name', '未知')
        work_year_raw = job_data.get('work_year', {})
        work_year_req = work_year_raw.get('value', '无要求') if isinstance(work_year_raw, dict) else str(work_year_raw)
        job_desc = job_data.get('job_info', '')
        work_history = self._format_work_history_detailed(resume)

        prompt = f"""你是一位资深HR。请深度分析候选人的工作经验与岗位的匹配度。

## 岗位要求
- 职位: {job_name}
- 经验要求: {work_year_req}
- 岗位描述: {job_desc[:300]}
{self._build_mandatory_section(mandatory_rule)}
## 候选人工作经历
{work_history}

## 评估要求
请从以下维度评分（满分{max_score}分）：
1. 工作年限（0-{max_score * 0.35:.0f}分）：是否符合要求年限，年限越长分数越高
2. 职位匹配度（0-{max_score * 0.35:.0f}分）：历史职位与目标职位的匹配度，考虑职业发展轨迹
3. 项目质量（0-{max_score * 0.3:.0f}分）：项目的复杂度、成果、技术含量、团队规模

## 评分标准
- {max_score * 0.9:.0f}-{max_score}分：经验丰富且高度匹配，有成功项目案例
- {max_score * 0.7:.0f}-{int(max_score * 0.9)}分：经验较好，基本匹配
- {max_score * 0.5:.0f}-{int(max_score * 0.7)}分：经验一般，部分匹配
- {max_score * 0.3:.0f}-{int(max_score * 0.5)}分：经验不足，匹配度低
- 0-{int(max_score * 0.3)}分：不匹配

请返回JSON格式：
{{
  "score": 数字（0-{max_score}）,
  "analysis": "评分理由（中文，100字以内）",
  "trajectory": "职业轨迹（上升/平稳/转型/下降）",
  "highlight": "最亮眼的一段经历（50字以内）"
}}"""

        return prompt

    def _format_hard_skills_prompt(self, resume: Dict, job_data: Dict, max_score: int, mandatory_rule: Dict = None) -> str:
        job_name = job_data.get('job_name', '未知')
        job_keywords = job_data.get('job_keywords', '')
        if isinstance(job_keywords, list):
            job_keywords = ', '.join(job_keywords)
        job_desc = job_data.get('job_info', '')

        skills = self._get_skills(resume)
        label_list = self._get_labels(resume)
        new_skills = self._get_new_skills(resume)
        all_skills = skills + new_skills
        skills_str = ', '.join(all_skills[:15]) if all_skills else '无'
        certificates = self._extract_certificates(resume)

        prompt = f"""你是一位技术面试官。请评估候选人的硬技能与岗位的匹配度。

## 岗位要求
- 职位: {job_name}
- 核心技能: {job_keywords}
- 岗位描述: {job_desc[:300]}
{self._build_mandatory_section(mandatory_rule)}
## 候选人技能
- 技能标签: {skills_str}
- 证书: {certificates if certificates else '无'}
- 个人标签: {', '.join(label_list[:10])}

## 评估要求
请从以下维度评分（满分{max_score}分）：
1. 技能栈匹配度（0-{max_score * 0.75:.0f}分）：核心技能是否满足JD要求，技术栈是否匹配
2. 技能深度（0-{max_score * 0.25:.0f}分）：技能掌握程度、项目应用情况、技术深度

## 加分项
- 如果有相关证书（如电工证、消防证等），额外加分（已在总分中体现）

## 评分标准
- {max_score * 0.9:.0f}-{max_score}分：技能栈完全匹配，掌握程度高
- {max_score * 0.7:.0f}-{int(max_score * 0.9)}分：技能栈基本匹配，掌握程度较好
- {max_score * 0.5:.0f}-{int(max_score * 0.7)}分：部分技能匹配，掌握程度一般
- {max_score * 0.3:.0f}-{int(max_score * 0.5)}分：技能匹配度较低
- 0-{int(max_score * 0.3)}分：不匹配

请返回JSON格式：
{{
  "score": 数字（0-{max_score}）,
  "analysis": "评分理由（中文，80字以内）",
  "strengths": ["优势技能1", "优势技能2"],
  "weaknesses": ["缺失技能1", "缺失技能2"]
}}"""

        return prompt

    def _format_generic_prompt(self, dimension: str, resume: Dict, job_data: Dict, max_score: int) -> str:
        prompt = f"""请对简历进行{dimension}评分（满分{max_score}分）

## 岗位信息
{str(job_data)[:500]}

## 简历信息
{str(resume)[:500]}

请返回JSON格式：
{{
  "score": 数字（0-{max_score}）,
  "analysis": "评分理由"
}}"""

        return prompt

    def _format_work_history(self, resume: Dict) -> str:
        work_list = resume.get('work', [])
        if not work_list:
            return "无工作经历"
        works = []
        for work in work_list[:3]:
            company = work.get('company', '未知公司')
            position = work.get('position', '未知职位')
            start_date = work.get('startTime', '') or work.get('start_date', '')
            end_date = work.get('endTime', '') or work.get('end_date', '至今')
            work_str = f"{company}-{position} ({start_date}~{end_date})"
            works.append(work_str)
        return '; '.join(works)

    def _format_work_history_detailed(self, resume: Dict) -> str:
        work_list = resume.get('work', [])
        if not work_list:
            return "无工作经历"
        works = []
        for i, work in enumerate(work_list[:5]):
            company = work.get('company', '未知公司')
            position = work.get('position', '未知职位')
            industry = work.get('industryTag', '') or work.get('industry', '')
            start_date = work.get('startTime', '') or work.get('start_date', '')
            end_date = work.get('endTime', '') or work.get('end_date', '至今')
            work_desc = work.get('workDesc', '')
            work_item = f"{i+1}. {company} | {position} | {industry} | {start_date}~{end_date}"
            if work_desc:
                work_item += f"\n   工作内容: {work_desc[:200]}"
            works.append(work_item)
        return '\n'.join(works)

    def _extract_certificates(self, resume: Dict) -> str:
        skill_list = self._get_skills(resume)
        cert_keywords = ['证', '证书', '资格', '认证', 'PMP', 'CPA', 'CFA', '电工证', '消防']
        certificates = []
        for skill in skill_list:
            for keyword in cert_keywords:
                if keyword in skill:
                    certificates.append(skill)
                    break
        return ', '.join(certificates) if certificates else '无'

    def _format_mandatory_requirements(self, requirements: list) -> str:
        if not requirements:
            return "无要求"
        return '\n'.join(f"- {req}" for req in requirements)

    def _build_mandatory_section(self, mandatory_rule: Dict) -> str:
        if not mandatory_rule:
            return ""
        ai_checks = mandatory_rule.get('ai_required_checks', {})
        parts = []
        cert_cfg = ai_checks.get('certificates', {})
        if cert_cfg.get('enabled') and cert_cfg.get('items'):
            parts.append(f"**必须证书**: {', '.join(cert_cfg['items'])}")
        skill_cfg = ai_checks.get('skills', {})
        if skill_cfg.get('enabled') and skill_cfg.get('items'):
            parts.append(f"**必须技能**: {', '.join(skill_cfg['items'])}")
        if not parts:
            return ""
        return "\n## 强制规则\n该岗位有以下强制要求，请在评分时重点关注：\n" + "\n".join(f"- {p}" for p in parts) + "\n如候选人不满足以上强制要求，请在weaknesses中明确指出，并酌情扣分。\n"

    def _format_resume_summary(self, resume: Dict, idx: int) -> str:
        base_info = resume.get('baseInfo', {})
        expect_info = resume.get('resumeExpectInfo', {})
        recent_work = resume.get('recentWorkInfo', {})

        candidate_name = base_info.get('userName', f'候选人{idx}')
        resume_id = resume.get('encryptUserId', f'resume_{idx}')
        age = base_info.get('age', '')
        work_year = base_info.get('workYearStr', '') or base_info.get('workYear', '')
        degree = base_info.get('topDegreeStr', '')
        school = base_info.get('topSchoolName', '')
        major = base_info.get('topMajorStr', '')
        area = base_info.get('areaStr', '')

        expect_position = expect_info.get('expectWorkFuncStr', '')
        expect_salary_min = expect_info.get('expectMinSalary', '')
        expect_salary_max = expect_info.get('expectMaxSalary', '')
        expect_area = expect_info.get('expectJobAreaStr', '')

        recent_company = recent_work.get('recentCompany', '')
        recent_position = recent_work.get('recentPosition', '')

        work_history = self._format_work_history_detailed(resume)
        skills = ', '.join(self._get_skills(resume)[:15])
        labels = ', '.join(self._get_labels(resume)[:10])
        certificates = self._extract_certificates(resume)

        edu_list = resume.get('education', [])
        edu_str = ''
        if edu_list:
            edu_parts = []
            for e in edu_list[:3]:
                s = e.get('school', '')
                d = e.get('degreeStr', '')
                m = e.get('majorStr', '')
                edu_parts.append(f"{s} {d} {m}".strip())
            edu_str = '; '.join(edu_parts)

        expect_salary = ''
        if expect_salary_min and expect_salary_max:
            expect_salary = f'{expect_salary_min}-{expect_salary_max}'

        lines = [
            f"### 候选人{idx}：{candidate_name}（ID: {resume_id}）",
            f"- 年龄: {age} | 工龄: {work_year} | 学历: {degree} | 现居: {area}",
            f"- 学校: {school} {major}",
        ]
        if edu_str:
            lines.append(f"- 教育经历: {edu_str}")
        lines.append(f"- 最近职位: {recent_company} - {recent_position}")
        if expect_position:
            lines.append(f"- 期望职位: {expect_position}")
        if expect_salary:
            lines.append(f"- 期望薪资: {expect_salary}")
        if expect_area:
            lines.append(f"- 期望地点: {expect_area}")
        lines.append(f"- 工作经历:")
        lines.append(work_history)
        if skills:
            lines.append(f"- 技能标签: {skills}")
        if labels:
            lines.append(f"- 个人标签: {labels}")
        if certificates and certificates != '无':
            lines.append(f"- 证书: {certificates}")

        return '\n'.join(lines)

    def _format_batch_n_resumes_prompt(self, resumes: list, job_data: dict,
                                          job_title_max: int, work_exp_max: int,
                                          hard_skills_max: int,
                                          mandatory_certificates: list = None,
                                          mandatory_skills: list = None) -> str:
        if self.prompt_config and 'batch_n_resumes' in self.prompt_config.get('prompts', {}):
            template = self.prompt_config['prompts']['batch_n_resumes']['template']
            job_name = job_data.get('job_name', '未知')
            job_desc = job_data.get('job_info', '')[:1000]
            job_keywords = job_data.get('job_keywords', '')
            if isinstance(job_keywords, list):
                job_keywords = ', '.join(job_keywords)
            job_keywords = job_keywords[:500]

            resumes_text = ""
            for idx, resume in enumerate(resumes, 1):
                resumes_text += self._format_resume_summary(resume, idx) + "\n\n"
            try:
                return template.format(
                    resume_count=len(resumes),
                    job_name=job_name,
                    job_desc=job_desc,
                    job_keywords=job_keywords,
                    mandatory_certificates=self._format_mandatory_requirements(mandatory_certificates),
                    mandatory_skills=self._format_mandatory_requirements(mandatory_skills),
                    resumes_text=resumes_text,
                    job_title_max=job_title_max,
                    work_exp_max=work_exp_max,
                    hard_skills_max=hard_skills_max
                )
            except Exception as e:
                self.logger.error(f"Batch template substitution failed: {e}")

        job_name = job_data.get('job_name', '未知')
        job_desc = job_data.get('job_info', '')[:1000]
        job_keywords = job_data.get('job_keywords', '')
        if isinstance(job_keywords, list):
            job_keywords = ', '.join(job_keywords)
        job_keywords = job_keywords[:500]

        cert_text = self._format_mandatory_requirements(mandatory_certificates)
        skill_text = self._format_mandatory_requirements(mandatory_skills)

        resumes_text = ""
        for idx, resume in enumerate(resumes, 1):
            resumes_text += self._format_resume_summary(resume, idx) + "\n\n"

        job_title_high = job_title_max * 0.9
        job_title_mid_high = job_title_max * 0.7
        job_title_mid = job_title_max * 0.5
        job_title_low = job_title_max * 0.3

        work_exp_high = work_exp_max * 0.9
        work_exp_mid_high = work_exp_max * 0.7
        work_exp_mid = work_exp_max * 0.5
        work_exp_low = work_exp_max * 0.3

        hard_skills_high = hard_skills_max * 0.9
        hard_skills_mid_high = hard_skills_max * 0.7
        hard_skills_mid = hard_skills_max * 0.5
        hard_skills_low = hard_skills_max * 0.3

        prompt = f"""你是一位资深招聘专家。请批量评估以下{len(resumes)}位候选人与岗位的匹配度。

## 岗位信息
- 职位名称: {job_name}
- 职位描述: {job_desc}
- 核心要求: {job_keywords}

## 强制规则检查

### 必须证书
{cert_text}

### 必须技能
{skill_text}

**重要提示**：
- 上述强制要求为该岗位的必检项
- 证书检查：候选人在工作经历、技能标签中明确提及持有该证书，或使用了相关技能，视为满足
- 技能检查：候选人在工作经历中展示了该技能，或在技能标签中包含该技能，视为满足
- 关键词匹配即可，不需要完全一致

## 候选人名单
{resumes_text}

## 评估任务

### 任务1：强制规则检查
请检查每位候选人是否满足强制要求：
- **必须证书**：是否持有或使用过相关证书
- **必须技能**：是否掌握相关技能

### 任务2：维度评分
请对每位候选人的以下三个维度进行评分：

### 维度1：岗位匹配度（满分{job_title_max}分）

请从以下子维度评分：

#### 1.1 职位匹配度（满分{job_title_max}分）
- 期望职位/最近职位与目标岗位的匹配度
- 职业发展路径的连贯性和合理性
- 行业背景的相关性

#### 1.2 经验相关性（满分{job_title_max}分）
- 工作经历与岗位的关联度
- 行业背景是否匹配
- 岗位职能的对口程度

#### 1.3 技能匹配度（满分{job_title_max}分）
- 核心技能是否满足JD要求
- 技术栈是否匹配
- 技能广度和深度

**岗位匹配度评分标准**：
- {job_title_high:.0f}-{job_title_max}分：高度匹配
  - 期望职位或最近职位与JD完全一致
  - 行业背景高度相关，经验丰富
  - 技能完全满足要求
- {job_title_mid_high:.0f}-{job_title_high:.0f}分：较好匹配
  - 职位类别相关，经验较为丰富
  - 行业背景相关
  - 技能基本满足要求
- {job_title_mid:.0f}-{job_title_mid_high:.0f}分：基本匹配
  - 职位类别有一定关联性
  - 经验一般
  - 技能部分满足
- {job_title_low:.0f}-{job_title_mid:.0f}分：部分匹配
  - 职位类别关联性较弱
  - 经验不足或不太相关
  - 技能匹配度较低
- 0-{job_title_low:.0f}分：不匹配

---

### 维度2：工作经验（满分{work_exp_max}分）

请从以下子维度评分：

#### 2.1 工作年限（满分{work_exp_max * 0.35:.0f}分）
- 工作年限是否符合要求
- 年限越长分数越高
- 体现稳定性和成长性

#### 2.2 职位匹配度（满分{work_exp_max * 0.35:.0f}分）
- 历史职位与目标职位的匹配度
- 职业发展轨迹（上升/平稳/转型/下降）
- 职位晋升路径的合理性

#### 2.3 项目质量（满分{work_exp_max * 0.3:.0f}分）
- 项目的复杂度和技术含量
- 项目成果和影响力
- 团队规模和协作能力
- 项目经验的丰富程度

**工作经验评分标准**：
- {work_exp_high:.0f}-{work_exp_max}分：经验丰富且高度匹配
  - 工作年限满足或超过要求
  - 历史职位高度相关，职业发展轨迹向上
  - 有成功的项目案例，项目质量高
- {work_exp_mid_high:.0f}-{work_exp_high:.0f}分：经验较好，基本匹配
  - 工作年限基本满足
  - 职位匹配度较好
  - 有项目经验
- {work_exp_mid:.0f}-{work_exp_mid_high:.0f}分：经验一般，部分匹配
  - 工作年限略低
  - 职位部分匹配
  - 项目经验一般
- {work_exp_low:.0f}-{work_exp_mid:.0f}分：经验不足，匹配度低
  - 工作年限不足
  - 职位匹配度低
  - 项目经验较少
- 0-{work_exp_low:.0f}分：不匹配

---

### 维度3：硬技能（满分{hard_skills_max}分）

请从以下子维度评分：

#### 3.1 技能栈匹配度（满分{hard_skills_max * 0.75:.0f}分）
- 核心技能是否满足JD要求
- 技术栈是否匹配
- 必备技能的掌握程度

#### 3.2 技能深度（满分{hard_skills_max * 0.25:.0f}分）
- 技能掌握的深度和广度
- 项目应用情况
- 技术深度和创新能力
- 证书加分情况

**硬技能评分标准**：
- {hard_skills_high:.0f}-{hard_skills_max}分：技能栈完全匹配，掌握程度高
  - 核心技能100%满足JD要求
  - 技术栈完全匹配
  - 有相关证书加分
  - 技能深度突出
- {hard_skills_mid_high:.0f}-{hard_skills_high:.0f}分：技能栈基本匹配，掌握程度较好
  - 核心技能基本满足
  - 技术栈基本匹配
  - 掌握程度较好
- {hard_skills_mid:.0f}-{hard_skills_mid_high:.0f}分：部分技能匹配，掌握程度一般
  - 部分核心技能满足
  - 技术栈部分匹配
  - 掌握程度一般
- {hard_skills_low:.0f}-{hard_skills_mid:.0f}分：技能匹配度较低
  - 少量技能匹配
  - 技术栈不匹配
  - 掌握程度浅
- 0-{hard_skills_low:.0f}分：不匹配

---

## 返回格式
请严格按以下JSON格式返回（不要添加markdown标记）：
{{
  "results": [
    {{
      "resume_id": "候选人1的encryptUserId",
      "mandatory_check": {{
        "certificates_met": true/false,
        "skills_met": true/false,
        "missing_certificates": ["缺失的证书1", "缺失的证书2"],
        "missing_skills": ["缺失的技能1", "缺失的技能2"]
      }},
      "job_title": {{
        "score": 数字(0-{job_title_max}),
        "analysis": "评分理由",
        "strengths": ["优势1", "优势2"],
        "weaknesses": ["不足1", "不足2"]
      }},
      "work_experience": {{
        "score": 数字(0-{work_exp_max}),
        "analysis": "评分理由(100字以内)",
        "trajectory": "上升/平稳/转型/下降",
        "highlight": "最亮眼经历(50字以内)"
      }},
      "hard_skills": {{
        "score": 数字(0-{hard_skills_max}),
        "analysis": "评分理由(80字以内)",
        "strengths": ["优势技能1", "优势技能2"],
        "weaknesses": ["缺失技能1", "缺失技能2"]
      }}
    }},
    {{
      "resume_id": "候选人2的encryptUserId",
      "mandatory_check": {{ ... }},
      "job_title": {{ ... }},
      "work_experience": {{ ... }},
      "hard_skills": {{ ... }}
    }}
  ]
}}

**注意**：
1. 确保每个候选人的resume_id准确对应
2. 如果没有强制要求，certificates_met和skills_met都返回true，missing数组为空
3. 直接返回JSON，不要包含```标记
"""

        return prompt
