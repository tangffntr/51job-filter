import json
import re
import logging
from typing import Dict, Any, Tuple, List, Optional
from pathlib import Path

logger = logging.getLogger('jobfilter.rules')

RULES_PATH = Path(__file__).parent.parent.parent / "rules" / "default_rules.json"

DEGREE_LEVELS = {
    '初中及以下': 1, '初中': 1,
    '高中': 2, '职高': 2,
    '中技/中专': 3, '中技': 3, '中专': 3, '技校': 3,
    '大专': 4, '专科': 4,
    '本科': 5, '大学': 5,
    '硕士': 6, '研究生': 6,
    '博士': 7,
    '未知': 0
}

GRADE_THRESHOLDS = [
    ('S', 85, '优秀匹配，强烈推荐'),
    ('A', 70, '良好匹配，推荐面试'),
    ('B', 55, '基本匹配，可考虑'),
    ('C', 40, '匹配度一般，需要权衡'),
    ('D', 0, '不匹配，不推荐'),
]


class ScoringRules:
    def __init__(self, rules: dict = None):
        self.rules = rules or {}
        self._load_config(self.rules)

    DEFAULT_DIMENSION_MAX = {
        'job_title': 28,
        'work_experience': 28,
        'hard_skills': 20,
        'degree': 10,
        'salary': 6,
        'location': 5,
        'age': 3,
    }

    def _scale(self, dim_id: str, value: float) -> float:
        max_score = self._get_max_score(dim_id, self.DEFAULT_DIMENSION_MAX.get(dim_id, 28))
        default_max = self.DEFAULT_DIMENSION_MAX.get(dim_id, 28)
        if default_max > 0 and max_score != default_max:
            return round(value * max_score / default_max, 2)
        return value

    def _load_config(self, rules: dict):
        self.dimensions = {}
        for dim in rules.get('dimensions', []):
            self.dimensions[dim.get('id')] = {
                'name': dim.get('name', ''),
                'weight': dim.get('weight', 0),
                'max_score': dim.get('max_score', 0),
                'enabled': dim.get('enabled', True),
                'params': dim.get('params', {}),
            }
        self.grades = rules.get('grades', {})

    def _get_params(self, dim_id: str) -> dict:
        dim = self.dimensions.get(dim_id, {})
        return dim.get('params', {})

    def _get_max_score(self, dim_id: str, default: float) -> float:
        dim = self.dimensions.get(dim_id, {})
        return dim.get('max_score', default)

    @staticmethod
    def get_grade(score: float) -> Tuple[str, str]:
        for grade, threshold, desc in GRADE_THRESHOLDS:
            if score >= threshold:
                return grade, desc
        return 'D', '不匹配，不推荐'

    def calculate_job_title_score(self, resume: dict, job_data: dict) -> Tuple[float, str]:
        params = self._get_params('job_title')
        max_score = self._get_max_score('job_title', 28)
        job_func_code = ''
        func_type = job_data.get('func_type', [])
        if isinstance(func_type, list) and len(func_type) > 0:
            job_func_code = func_type[0].get('code', '') if isinstance(func_type[0], dict) else ''
        elif isinstance(func_type, str):
            job_func_code = func_type
        if not job_func_code:
            return min(self._scale('job_title', params.get('missing', 14)), max_score), "岗位职能信息缺失，给中间分"
        match_scores = []
        match_details = []
        expect_func_code = resume.get('resumeExpectInfo', {}).get('expectWorkFunc', '')
        if expect_func_code and expect_func_code == job_func_code:
            expect_str = resume.get('resumeExpectInfo', {}).get('expectWorkFuncStr', '')
            score = self._scale('job_title', params.get('expect_work_func', 28))
            match_scores.append(score)
            match_details.append(f"期望职位匹配：{expect_str}({expect_func_code})")
        recent_func_code = resume.get('recentWorkInfo', {}).get('recentFuncType', '')
        if recent_func_code and recent_func_code == job_func_code:
            recent_str = resume.get('recentWorkInfo', {}).get('recentPosition', '')
            score = self._scale('job_title', params.get('recent_func_type', 24))
            match_scores.append(score)
            match_details.append(f"最近工作匹配：{recent_str}({recent_func_code})")
        work_list = resume.get('work', [])
        for work in work_list:
            work_func_code = work.get('workFunc', '')
            if work_func_code and work_func_code == job_func_code:
                position = work.get('position', '')
                score = self._scale('job_title', params.get('work_func', 18))
                match_scores.append(score)
                match_details.append(f"历史工作匹配：{position}({work_func_code})")
                break
        if match_scores:
            best_score = max(match_scores)
            best_detail = match_details[match_scores.index(best_score)]
            return min(best_score, max_score), best_detail
        return 0, "职位不匹配"

    def calculate_work_experience_score(self, resume: dict, job_data: dict, job_keywords: list) -> Tuple[float, str]:
        params = self._get_params('work_experience')
        max_score = self._get_max_score('work_experience', 28)
        work_list = resume.get('work', [])
        if not work_list:
            return 0, "无工作经历"
        time_weights = params.get('time_weights', [1.0, 0.8, 0.6, 0.4, 0.2])
        max_works = params.get('max_works', 5)
        position_max = self._scale('work_experience', params.get('position_max', 12))
        industry_max = self._scale('work_experience', params.get('industry_max', 8))
        score = 0
        analyses = []
        for i, work in enumerate(work_list[:max_works]):
            time_weight = time_weights[min(i, len(time_weights) - 1)]
            position = work.get('position', '')
            company = work.get('company', '')
            industry = work.get('industryTag', '')
            work_score = 0
            work_analysis = []
            position_match = self._match_position(position, job_keywords)
            if position_match >= 10:
                work_score += position_max
                work_analysis.append(f"职位'{position}'高度相关")
            elif position_match >= 5:
                work_score += position_max * 0.67
                work_analysis.append(f"职位'{position}'部分相关")
            elif position_match > 0:
                work_score += position_max * 0.33
                work_analysis.append(f"职位'{position}'略有相关")
            industry_match = self._match_industry(industry, job_keywords)
            if industry_match >= 7:
                work_score += industry_max
                work_analysis.append(f"行业'{industry}'匹配")
            elif industry_match >= 4:
                work_score += industry_max * 0.75
                work_analysis.append(f"行业'{industry}'相关")
            elif industry_match > 0:
                work_score += industry_max * 0.38
                work_analysis.append(f"行业'{industry}'略相关")
            weighted_score = work_score * time_weight
            score += weighted_score
            if work_analysis:
                analysis_text = f"{company}-{position}: " + ", ".join(work_analysis)
                analyses.append(analysis_text)
        final_score = min(score, max_score)
        analysis_text = "; ".join(analyses) if analyses else "工作经历与岗位匹配度低"
        return round(final_score, 1), analysis_text

    @staticmethod
    def _match_position(position: str, job_keywords: list) -> int:
        if not position:
            return 0
        position_lower = position.lower()
        score = 0
        for keyword in job_keywords:
            if keyword.lower() in position_lower:
                score += 5
        special_keywords = ['维修', '维护', '技工', '工程师', '主管', '领班']
        for kw in special_keywords:
            if kw in position:
                score += 3
        return min(score, 15)

    @staticmethod
    def _match_industry(industry: str, job_keywords: list) -> int:
        if not industry:
            return 0
        industry_lower = industry.lower()
        score = 0
        for keyword in job_keywords:
            if keyword.lower() in industry_lower:
                score += 4
        special_industries = ['物业', '工厂', '制造', '房地产', '建筑']
        for ind in special_industries:
            if ind in industry:
                score += 3
        return min(score, 10)

    def calculate_skills_score(self, resume: dict, job_keywords: list) -> Tuple[float, str]:
        params = self._get_params('hard_skills')
        max_score = self._get_max_score('hard_skills', 20)
        resume_skills = self._extract_all_skills_excluding_industry(resume)
        required_skills = set(k.lower() for k in job_keywords)
        intersection = resume_skills & required_skills
        union = resume_skills | required_skills
        if len(union) == 0:
            return 0, "无技能信息"
        jaccard_score = len(intersection) / len(union)
        jaccard_weight = self._scale('hard_skills', params.get('jaccard_weight', 20))
        final_score = round(jaccard_score * jaccard_weight, 1)
        bonus = 0
        bonus_items = []
        bonus_scores = params.get('bonus_scores', {})
        for skill_name, bonus_score in bonus_scores.items():
            for rk in resume_skills:
                if skill_name.lower() in rk:
                    bonus += bonus_score
                    bonus_items.append(skill_name)
                    break
        final_score = min(final_score + bonus, max_score)
        analysis_parts = []
        if intersection:
            analysis_parts.append(f"匹配{len(intersection)}/{len(required_skills)}个技能")
        if bonus_items:
            analysis_parts.append(f"额外加分: {', '.join(bonus_items)}")
        analysis_text = "; ".join(analysis_parts) if analysis_parts else "无匹配关键词"
        return final_score, analysis_text

    @staticmethod
    def _extract_all_skills_excluding_industry(resume: dict) -> set:
        skills = set()
        for work in resume.get('work', []):
            skills.add(work.get('position', ''))
            skills.add(work.get('workFuncStr', ''))
        base_info = resume.get('baseInfo', {})
        skills.add(base_info.get('topMajorStr', ''))
        skills.update(resume.get('labelList', []) or resume.get('labels', []))
        skills.update(resume.get('labelSkillList', []) or resume.get('skills', []))
        skills.update(resume.get('labelNewSkillList', []))
        skills.update(resume.get('labelResumeKeySkillList', []))
        label_tag_detail = resume.get('labelTagDetail') or {}
        if 'labelTagList' in label_tag_detail:
            for tag_info in label_tag_detail['labelTagList']:
                if 'tags' in tag_info:
                    skills.update(tag_info['tags'])
        recent_work = resume.get('recentWorkInfo', {})
        skills.add(recent_work.get('recentPosition', ''))
        skills.add(recent_work.get('recentFuncTypeStr', ''))
        return {s.lower() for s in skills if s and s != ''}

    def calculate_degree_score(self, resume: dict, job_data: dict) -> Tuple[float, str]:
        params = self._get_params('degree')
        max_score = self._get_max_score('degree', 10)
        degree = resume.get('baseInfo', {}).get('topDegreeStr', '')
        if not degree or degree == '':
            return 0, "学历信息缺失"
        degree_requirement = job_data.get('degree_from', {}).get('value', '') if isinstance(job_data.get('degree_from'), dict) else job_data.get('degree_from', '')
        degree_levels = DEGREE_LEVELS
        if degree not in degree_levels:
            return 0, f"无法识别学历: {degree}"
        if degree_requirement and degree_requirement in degree_levels:
            requirement_level = degree_levels[degree_requirement]
            candidate_level = degree_levels[degree]
            if candidate_level >= requirement_level:
                score = max_score
                analysis = f"{degree}，符合要求({degree_requirement}及以上)"
            else:
                partial_score = max_score * 0.4
                score = round(partial_score, 1)
                analysis = f"{degree}，低于要求({degree_requirement})"
        else:
            degree_score_map = {'博士': 10, '硕士': 9, '本科': 7, '大专': 5, '高中': 3, '初中': 1, '未知': 0}
            score = degree_score_map.get(degree, 0)
            score = min(score, max_score)
            score = round(score, 1)
            analysis = f"{degree}"
        return score, analysis

    def calculate_salary_score(self, resume: dict, job_data: dict) -> Tuple[float, str]:
        params = self._get_params('salary')
        max_score = self._get_max_score('salary', 6)
        expect_salary = resume.get('resumeExpectInfo', {}).get('expectSalary', '')
        default_score = params.get('default', round(max_score * 0.67, 1))
        if not expect_salary or expect_salary == '':
            return default_score, "期望薪资未填写"
        match = re.search(r'(\d+)', expect_salary)
        if not match:
            return 0, "薪资格式错误"
        try:
            salary_num = int(match.group(1))
        except (ValueError, TypeError):
            return 0, "薪资解析失败"
        salary_from = job_data.get('salary_from', 0)
        salary_to = job_data.get('salary_to', 99999)
        if salary_from == 0 and salary_to == 99999:
            return max_score, f"{expect_salary}"
        if salary_num <= salary_to:
            if salary_num < salary_from:
                return max_score, f"{expect_salary}，低于预算下限"
            else:
                return max_score, f"{expect_salary}，符合预算"
        excess_ratio = (salary_num - salary_to) / salary_to
        if excess_ratio <= 0.2:
            score = max_score * (1 - excess_ratio / 0.2 * 0.67)
            score = round(score, 1)
            score = max(round(max_score * 0.67, 1), score)
            return score, f"{expect_salary}，超出预算{excess_ratio*100:.0f}%"
        else:
            min_score = round(max_score * 0.1, 1)
            return min_score, f"{expect_salary}，超出预算太多"

    def calculate_location_score(self, resume: dict, job_data: dict) -> Tuple[float, str]:
        params = self._get_params('location')
        max_score = self._get_max_score('location', 5)
        work_area = job_data.get('work_area', {}).get('value', '') if isinstance(job_data.get('work_area'), dict) else job_data.get('work_area', '')
        missing_default = params.get('missing', max_score)
        if not work_area:
            return missing_default, "工作地点信息缺失"
        expect_area = resume.get('resumeExpectInfo', {}).get('expectJobAreaStr', '')
        current_area = resume.get('baseInfo', {}).get('areaStr', '')
        exact_match_score = params.get('exact', max_score)
        current_location_score = params.get('current_location', round(max_score * 0.8, 1))
        same_province_score = params.get('same_province', round(max_score * 0.4, 1))
        if expect_area and work_area in expect_area:
            return exact_match_score, f"期望地区匹配：{expect_area}"
        if current_area and work_area in current_area:
            return current_location_score, f"当前在目标地：{current_area}"
        if current_area and work_area:
            current_province = current_area[:2] if len(current_area) >= 2 else current_area
            work_province = work_area[:2] if len(work_area) >= 2 else work_area
            if current_province == work_province:
                return same_province_score, f"同省：{current_area} → {work_area}"
        if current_area:
            return 0, f"异地：{current_area} → {work_area}"
        else:
            partial_score = round(max_score * 0.4, 1)
            return partial_score, "地区信息缺失"

    def calculate_age_score(self, resume: dict, job_data: dict) -> Tuple[float, str]:
        params = self._get_params('age')
        max_score = self._get_max_score('age', 3)
        age_str = resume.get('baseInfo', {}).get('age', '')
        if not age_str or age_str == '':
            return params.get('missing_score', 0), "年龄信息缺失"
        try:
            age = int(age_str)
        except (ValueError, TypeError):
            return params.get('format_error_score', 0), "年龄格式错误"
        age_from = job_data.get('age_from', 25)
        age_to = job_data.get('age_to', 48)
        if isinstance(age_from, dict):
            age_from = age_from.get('value', 25)
        if isinstance(age_to, dict):
            age_to = age_to.get('value', 48)
        slightly_over = params.get('slightly_over', round(max_score * 0.67, 1))
        acceptable_range = params.get('acceptable_range', 10)
        if age_from <= age <= age_to:
            score = max_score
            analysis = f"{age}岁，符合要求({age_from}-{age_to}岁)"
        elif age_from - acceptable_range <= age < age_from:
            score = slightly_over
            analysis = f"{age}岁，略低于要求({age_from}岁)"
        elif age_to < age <= age_to + acceptable_range:
            score = slightly_over
            analysis = f"{age}岁，略高于要求({age_to}岁)"
        else:
            min_score = max(1, round(max_score * 0.1, 1))
            score = min_score
            if age < age_from - acceptable_range:
                analysis = f"{age}岁，偏小"
            else:
                analysis = f"{age}岁，偏大"
        return score, analysis

    def check_objective_filters(self, resume: dict, mandatory_rules: dict) -> Tuple[bool, List[str]]:
        reasons = []
        obj_filters = mandatory_rules.get('objective_filters', {})

        degree_filter = obj_filters.get('degree', {})
        if degree_filter.get('enabled', False):
            min_degree_code = degree_filter.get('degree_code', '')
            if min_degree_code:
                resume_degree = resume.get('baseInfo', {}).get('topDegreeStr', '')
                resume_degree_code = resume.get('baseInfo', {}).get('topDegree', '')
                if resume_degree_code:
                    try:
                        if int(resume_degree_code) < int(min_degree_code):
                            min_degree_name = degree_filter.get('min_degree', '')
                            reasons.append(f"学历不足：要求{min_degree_name}以上，当前{resume_degree}")
                    except (ValueError, TypeError):
                        pass
                elif resume_degree:
                    degree_mapping = {
                        '博士': '8', '硕士': '7', '研究生': '7',
                        '本科': '6', '大学': '6',
                        '大专': '5', '专科': '5',
                        '中技': '4', '中专': '4', '技校': '4',
                        '高中': '2', '职高': '2',
                        '初中': '1', '初中及以下': '1'
                    }
                    resume_degree_level = 0
                    for level_name, level_code in degree_mapping.items():
                        if level_name in resume_degree:
                            resume_degree_level = int(level_code)
                            break
                    if resume_degree_level > 0 and resume_degree_level < int(min_degree_code):
                        min_degree_name = degree_filter.get('min_degree', '')
                        reasons.append(f"学历不足：要求{min_degree_name}以上，当前{resume_degree}")

        age_filter = obj_filters.get('age', {})
        if age_filter.get('enabled', False):
            min_age = age_filter.get('min_age')
            max_age = age_filter.get('max_age')
            if min_age is not None or max_age is not None:
                resume_age = resume.get('baseInfo', {}).get('age')
                if resume_age:
                    try:
                        resume_age_int = int(resume_age)
                        if min_age is not None and resume_age_int < min_age:
                            reasons.append(f"年龄过小：要求{min_age}岁以上，当前{resume_age}岁")
                        if max_age is not None and resume_age_int > max_age:
                            reasons.append(f"年龄过大：要求{max_age}岁以下，当前{resume_age}岁")
                    except (ValueError, TypeError):
                        pass

        work_year_filter = obj_filters.get('work_year', {})
        if work_year_filter.get('enabled', False):
            min_work_years = work_year_filter.get('min_work_years')
            if min_work_years is not None:
                resume_work_year = resume.get('baseInfo', {}).get('workYearStr', '')
                if resume_work_year:
                    match = re.search(r'(\d+)', resume_work_year)
                    if match:
                        resume_years = int(match.group(1))
                        if resume_years < min_work_years:
                            reasons.append(f"工作年限不足：要求{min_work_years}年以上，当前{resume_work_year}")

        gender_filter = obj_filters.get('gender', {})
        if gender_filter.get('enabled', False):
            required_gender = gender_filter.get('required_gender', '')
            if required_gender:
                resume_gender_code = resume.get('baseInfo', {}).get('gender', '')
                if resume_gender_code and resume_gender_code != required_gender:
                    reasons.append(f"性别不符")

        return len(reasons) == 0, reasons


def _load_rules(db=None) -> dict:
    if db:
        try:
            from src.infrastructure.database import Setting
            s = db.query(Setting).filter(Setting.key == "scoring_rules").first()
            if s and s.value:
                return s.value
        except Exception as e:
            logger.warning(f"Failed to load rules from DB: {e}")
    try:
        with open(RULES_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Failed to load rules file, using defaults: {e}")
        return {}


def _deep_merge(base: dict, override: dict) -> dict:
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def check_mandatory_filters(resume: dict, mandatory_rules: dict) -> Tuple[bool, str]:
    scorer = ScoringRules({})
    passed, reasons = scorer.check_objective_filters(resume, mandatory_rules)
    return passed, '; '.join(reasons)


def score_resume(resume_raw: dict, job_raw: dict, rules: dict = None, mandatory_rules: dict = None) -> dict:
    if rules is None:
        rules = _load_rules()
    if mandatory_rules is None:
        mandatory_rules = rules.get('mandatory_rules', {})

    scorer = ScoringRules(rules)

    from src.services.keyword_extractor import KeywordExtractor
    job_keywords = KeywordExtractor.extract_job_keywords(job_raw)

    passed, filter_reasons = scorer.check_objective_filters(resume_raw, mandatory_rules or {})
    mismatch_reasons = []
    if not passed:
        mismatch_reasons = filter_reasons
    job_title_score, job_title_analysis = scorer.calculate_job_title_score(resume_raw, job_raw)
    work_exp_score, work_exp_analysis = scorer.calculate_work_experience_score(resume_raw, job_raw, job_keywords)
    skills_score, skills_analysis = scorer.calculate_skills_score(resume_raw, job_keywords)
    degree_score, degree_analysis = scorer.calculate_degree_score(resume_raw, job_raw)
    salary_score, salary_analysis = scorer.calculate_salary_score(resume_raw, job_raw)
    location_score, location_analysis = scorer.calculate_location_score(resume_raw, job_raw)
    age_score, age_analysis = scorer.calculate_age_score(resume_raw, job_raw)

    total = round(
        job_title_score + work_exp_score + skills_score +
        degree_score + salary_score + location_score + age_score,
        1
    )
    grade, grade_desc = ScoringRules.get_grade(total)

    return {
        "job_title_score": job_title_score,
        "job_title_analysis": job_title_analysis,
        "work_exp_score": work_exp_score,
        "work_exp_analysis": work_exp_analysis,
        "skills_score": skills_score,
        "skills_analysis": skills_analysis,
        "degree_score": degree_score,
        "degree_analysis": degree_analysis,
        "salary_score": salary_score,
        "salary_analysis": salary_analysis,
        "location_score": location_score,
        "location_analysis": location_analysis,
        "age_score": age_score,
        "age_analysis": age_analysis,
        "total_score": total,
        "grade": grade,
        "grade_desc": grade_desc,
        "mismatch_reasons": mismatch_reasons,
        "mandatory_passed": passed,
    }


def re_score_resumes(db, job_id: str = None) -> int:
    from src.infrastructure.database import Resume, Job, Setting
    query = db.query(Resume)
    if job_id:
        query = query.filter(Resume.job_id == job_id)
    resumes = query.all()
    rules = _load_rules(db)
    mandatory_rules_all = {}
    try:
        mr_setting = db.query(Setting).filter(Setting.key == "mandatory_rules").first()
        if mr_setting and mr_setting.value:
            mandatory_rules_all = mr_setting.value
    except Exception:
        pass
    scored = 0
    for r in resumes:
        resume_raw = r.raw_data
        if not resume_raw:
            continue
        job_row = db.query(Job).filter(Job.job_id == r.job_id).first()
        if not job_row:
            continue
        job_raw = job_row.raw_data
        if not job_raw:
            continue
        if not job_raw.get('func_type') and job_row.func_code:
            job_raw = dict(job_raw)
            job_raw['func_type'] = [{'code': str(job_row.func_code), 'value': job_row.func_type or ''}]
        job_mr = mandatory_rules_all.get(r.job_id, {})
        if not job_mr.get('enabled', False):
            job_mr = {}
        result = score_resume(resume_raw, job_raw, rules, job_mr)
        r.score = result
        scored += 1
    if scored > 0:
        db.commit()
    return scored
