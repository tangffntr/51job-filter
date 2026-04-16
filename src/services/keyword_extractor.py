import re
import logging
from typing import List, Dict, Tuple, Optional

logger = logging.getLogger('jobfilter.rules')

MAINTENANCE_KEYWORDS = [
    '维修', '维护', '保养', '检修', '设备维护', '设备维修',
    '机修', '检修工', '维修工', '维修技师', '维修工程师',
    '设备管理', '预防性维护', '故障排除', '设备巡检',
]

ELECTRICIAN_KEYWORDS = [
    '电工', '电气', '电气维修', '电气安装', '强弱电',
    '低压电工', '高压电工', '电气工程师', '电气技术员',
    '配电', '电线', '电缆', '变电', '开关柜',
]

FIRE_SECURITY_KEYWORDS = [
    '消防', '安保', '保安', '安全', '安防', '监控',
    '消防安全', '消防设施', '消防维保', '安全管理',
    '门岗', '巡逻', '消防员', '安全员',
]

FACILITY_KEYWORDS = [
    '物业', '后勤', '设施', '保洁', '绿化', '环境',
    '物业管理', '设施管理', '后勤管理', '园区管理',
    '环境管理', '停车场', '会所', '管家',
]


class KeywordExtractor:
    @staticmethod
    def extract_job_keywords(job_data: dict) -> List[str]:
        keywords = []
        func_type = job_data.get('func_type', [])
        if isinstance(func_type, list):
            for ft in func_type:
                if isinstance(ft, dict):
                    value = ft.get('value', '')
                    if value:
                        keywords.append(value)
                elif isinstance(ft, str) and ft:
                    keywords.append(ft)

        job_name = job_data.get('job_name', '')
        if job_name:
            keywords.append(job_name)

        job_keywords = job_data.get('job_keywords', [])
        if isinstance(job_keywords, list):
            keywords.extend(job_keywords)
        elif isinstance(job_keywords, str) and job_keywords:
            keywords.extend([k.strip() for k in job_keywords.split(',') if k.strip()])

        job_info = job_data.get('job_info', '')
        if job_info:
            info_keywords = KeywordExtractor._extract_from_text(job_info)
            keywords.extend(info_keywords)

        welfare = job_data.get('job_welfare', '')
        if welfare:
            welfare_parts = [w.strip() for w in welfare.split(',') if w.strip()]
            keywords.extend(welfare_parts)

        pskill_detail = job_data.get('pskill_detail') or job_data.get('pskill_code_detail', [])
        if isinstance(pskill_detail, list):
            for ps in pskill_detail:
                if isinstance(ps, dict):
                    name = ps.get('name', '') or ps.get('value', '')
                    if name:
                        keywords.append(name)
                elif isinstance(ps, str) and ps:
                    keywords.append(ps)

        seen = set()
        unique = []
        for kw in keywords:
            kw_lower = kw.lower()
            if kw_lower not in seen and kw:
                seen.add(kw_lower)
                unique.append(kw)
        return unique

    @staticmethod
    def _extract_from_text(text: str) -> List[str]:
        if not text:
            return []
        text = re.sub(r'<[^>]*>', '', text)
        stop_words = {'的', '了', '和', '与', '或', '等', '及', '中', '在', '有', '是', '为', '到', '上', '下'}
        parts = re.split(r'[，。、；：\s,;:\n\r]+', text)
        keywords = []
        for part in parts:
            part = part.strip()
            if part and len(part) >= 2 and part not in stop_words:
                keywords.append(part)
        return keywords

    @staticmethod
    def extract_resume_keywords(resume: dict) -> List[str]:
        keywords = []
        skills = set()
        label_skill_list = resume.get('labelSkillList', []) or resume.get('skills', [])
        if isinstance(label_skill_list, list):
            skills.update(label_skill_list)
        label_list = resume.get('labelList', []) or resume.get('labels', [])
        if isinstance(label_list, list):
            skills.update(label_list)
        label_new = resume.get('labelNewSkillList', [])
        if isinstance(label_new, list):
            skills.update(label_new)
        label_key = resume.get('labelResumeKeySkillList', [])
        if isinstance(label_key, list):
            skills.update(label_key)
        keywords.extend([s for s in skills if s])

        base_info = resume.get('baseInfo', {})
        major = base_info.get('topMajorStr', '')
        if major:
            keywords.append(major)

        recent_work = resume.get('recentWorkInfo', {})
        recent_position = recent_work.get('recentPosition', '')
        if recent_position:
            keywords.append(recent_position)
        recent_func = recent_work.get('recentFuncTypeStr', '')
        if recent_func:
            keywords.append(recent_func)

        for work in resume.get('work', []):
            position = work.get('position', '')
            if position:
                keywords.append(position)
            func_str = work.get('workFuncStr', '')
            if func_str:
                keywords.append(func_str)

        seen = set()
        unique = []
        for kw in keywords:
            kw_lower = kw.lower()
            if kw_lower not in seen and kw:
                seen.add(kw_lower)
                unique.append(kw)
        return unique

    @staticmethod
    def calculate_keyword_match_score(resume_keywords: List[str], job_keywords: List[str]) -> Tuple[float, dict]:
        if not job_keywords:
            return 0.0, {'matched': [], 'missing': [], 'extra': []}
        resume_set = {k.lower() for k in resume_keywords}
        job_set = {k.lower() for k in job_keywords}
        matched = resume_set & job_set
        missing = job_set - resume_set
        extra = resume_set - job_set
        if len(job_set) == 0:
            score = 0.0
        else:
            score = len(matched) / len(job_set)
        matched_original = [k for k in resume_keywords if k.lower() in matched]
        missing_original = [k for k in job_keywords if k.lower() in missing]
        return score, {
            'matched': list(set(matched_original)),
            'missing': list(set(missing_original)),
            'extra': list(extra),
        }

    @staticmethod
    def check_special_requirements(job_data: dict) -> Dict[str, bool]:
        job_name = job_data.get('job_name', '').lower()
        job_keywords = KeywordExtractor.extract_job_keywords(job_data)
        all_text = job_name + ' ' + ' '.join(job_keywords)
        return {
            'maintenance': any(kw in all_text for kw in MAINTENANCE_KEYWORDS),
            'electrician': any(kw in all_text for kw in ELECTRICIAN_KEYWORDS),
            'fire_security': any(kw in all_text for kw in FIRE_SECURITY_KEYWORDS),
            'facility': any(kw in all_text for kw in FACILITY_KEYWORDS),
        }
