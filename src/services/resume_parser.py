import re
from typing import Dict, Any, List, Optional


def _clean_html_tags(text) -> str:
    if not text:
        return ''
    return re.sub(r'<[^>]*>', '', str(text)).strip()


def parse_resume(item: dict) -> dict:
    if not item:
        return {}

    base = item.get('baseInfo') or {}
    expect = item.get('resumeExpectInfo') or {}
    recent = item.get('recentWorkInfo') or {}
    work_list = item.get('work') or []
    edu_list = item.get('education') or []
    label_list = item.get('labelList') or item.get('labels') or []
    label_skill_list = item.get('labelSkillList') or item.get('skills') or []

    skills = []
    if isinstance(label_skill_list, list):
        skills.extend(label_skill_list)
    if isinstance(label_list, list):
        skills.extend(label_list)
    label_new = item.get('labelNewSkillList') or []
    if isinstance(label_new, list):
        skills.extend(label_new)
    label_key = item.get('labelResumeKeySkillList') or []
    if isinstance(label_key, list):
        skills.extend(label_key)
    skills = [s for s in skills if s]

    labels = []
    if isinstance(label_list, list):
        labels = [s for s in label_list if s]

    work_experience = []
    for w in work_list:
        if not isinstance(w, dict):
            continue
        work_experience.append({
            'company': _clean_html_tags(w.get('company', '')),
            'position': _clean_html_tags(w.get('position', '')),
            'industry': _clean_html_tags(w.get('industryTag', '')),
            'industryTag': _clean_html_tags(w.get('industryTag', '')),
            'workFunc': w.get('workFunc', ''),
            'workFuncStr': w.get('workFuncStr', ''),
            'startDate': w.get('startDate', ''),
            'endDate': w.get('endDate', ''),
            'workDesc': _clean_html_tags(w.get('workDesc', '')),
        })

    education = []
    for e in edu_list:
        if not isinstance(e, dict):
            continue
        education.append(e)

    expect_salary = expect.get('expectSalary', '')
    expect_salary_min = 0
    expect_salary_max = 0
    try:
        expect_salary_min = int(expect.get('expectMinSalary', 0) or 0)
    except (ValueError, TypeError):
        pass
    try:
        expect_salary_max = int(expect.get('expectMaxSalary', 0) or 0)
    except (ValueError, TypeError):
        pass

    result = {
        'encrypt_user_id': item.get('encryptUserId', '') or item.get('encrypt_user_id', ''),
        'user_name': _clean_html_tags(base.get('userName', '') or base.get('name', '')),
        'sex': base.get('sexStr', '') or base.get('sex', ''),
        'age': base.get('age', ''),
        'work_year': base.get('workYearStr', ''),
        'degree': base.get('topDegreeStr', ''),
        'school': _clean_html_tags(base.get('topSchoolName', '') or base.get('schoolName', '')),
        'major': _clean_html_tags(base.get('topMajorStr', '')),
        'area': base.get('areaStr', ''),
        'expect_area': expect.get('expectJobAreaStr', ''),
        'expect_func': expect.get('expectWorkFuncStr', ''),
        'expect_salary': expect_salary,
        'recent_company': _clean_html_tags(recent.get('recentCompany', '')),
        'recent_position': _clean_html_tags(recent.get('recentPosition', '')),
        'recent_industry': _clean_html_tags(recent.get('recentIndustryStr', '')),
        'skills': skills,
        'labels': labels,
        'is_active': item.get('isActive', '') or item.get('activeStatus', ''),
        'work_experience': work_experience,
        'education': education,
        'sex_str': base.get('sexStr', ''),
        'pic_url': base.get('picUrl', ''),
        'active_type': item.get('jobSeekerActiveType', ''),
        'expect_salary_min': expect_salary_min,
        'expect_salary_max': expect_salary_max,
        'expect_area_code': expect.get('expectJobArea', ''),
        'expect_func_code': expect.get('expectWorkFunc', ''),
        'top_school': base.get('topSchoolName', ''),
        'graduate_year': base.get('graduateYear', ''),
        'raw_data': item,
    }
    return result
