from fastapi import APIRouter, Depends, HTTPException

from src.api.dependencies import get_settings_service, get_job_service
from src.services.settings_service import SettingsService
from src.services.job_service import JobService

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
def get_all_settings(service: SettingsService = Depends(get_settings_service)):
    return {"code": 0, "message": "success", "data": service.get_all_settings()}


@router.get("/{key}")
def get_setting(key: str, service: SettingsService = Depends(get_settings_service)):
    result = service.get_setting(key)
    if not result:
        raise HTTPException(status_code=404, detail="Setting not found")
    return {"code": 0, "message": "success", "data": result}


@router.put("/{key}")
def set_setting(
    key: str,
    value: dict,
    service: SettingsService = Depends(get_settings_service),
):
    result = service.set_setting(key, value)
    return {"code": 0, "message": "success", "data": result}


@router.put("")
def batch_update_settings(
    data: dict,
    service: SettingsService = Depends(get_settings_service),
):
    results = {}
    for key, value in data.items():
        if isinstance(value, (dict, list, str, int, float, bool)):
            results[key] = service.set_setting(key, value)
    return {"code": 0, "message": "success", "data": results}


@router.post("/auto-extract-mandatory")
def auto_extract_mandatory(
    data: dict,
    settings_service: SettingsService = Depends(get_settings_service),
    job_service: JobService = Depends(get_job_service),
):
    import re
    import logging
    from src.infrastructure.database import Setting

    job_id = data.get("job_id", "")
    if not job_id:
        raise HTTPException(status_code=400, detail="job_id is required")

    job_row = job_service.get_job_by_external_id(job_id)
    if not job_row:
        raise HTTPException(status_code=404, detail="Job not found")

    job_data = job_row.raw_data or {}
    rule = {
        "job_id": job_id,
        "job_name": job_row.job_name or "",
        "enabled": True,
        "objective_filters": {
            "degree": {"enabled": False, "min_degree": "", "degree_code": ""},
            "age": {"enabled": False, "min_age": 18, "max_age": 65},
            "work_year": {"enabled": False, "min_work_years": 0},
            "gender": {"enabled": False, "required_gender": "不限"},
        },
        "ai_required_checks": {
            "certificates": {"enabled": False, "items": []},
            "skills": {"enabled": False, "items": []},
        },
    }

    degree_from = job_data.get("degree_from")
    if isinstance(degree_from, dict) and degree_from.get("code"):
        rule["objective_filters"]["degree"] = {
            "enabled": True,
            "min_degree": degree_from.get("value", ""),
            "degree_code": degree_from.get("code", ""),
        }
    elif job_row.degree_from:
        val = job_row.degree_from if isinstance(job_row.degree_from, str) else str(job_row.degree_from)
        if val and val not in ("不限", ""):
            rule["objective_filters"]["degree"] = {"enabled": True, "min_degree": val, "degree_code": ""}

    age_from = job_data.get("age_from") or job_row.age_from
    age_to = job_data.get("age_to") or job_row.age_to
    if age_from or age_to:
        rule["objective_filters"]["age"] = {
            "enabled": True,
            "min_age": int(age_from) if age_from else 18,
            "max_age": int(age_to) if age_to else 65,
        }

    work_year_raw = job_data.get("work_year") or job_row.work_year or ""
    if isinstance(work_year_raw, dict):
        work_year_raw = work_year_raw.get("value", "")
    work_year_str = str(work_year_raw)
    match = re.search(r"(\d+)", work_year_str)
    if match:
        rule["objective_filters"]["work_year"] = {
            "enabled": True,
            "min_work_years": int(match.group(1)),
        }

    ai_setting = settings_service.db.query(Setting).filter(Setting.key == "ai_config").first()
    ai_config = ai_setting.value if ai_setting else {}
    if not ai_config:
        scoring_setting = settings_service.db.query(Setting).filter(Setting.key == "scoring_rules").first()
        if scoring_setting and scoring_setting.value:
            ai_config = scoring_setting.value.get("ai_config", {})

    if ai_config.get("enabled") and ai_config.get("api_key"):
        try:
            from src.services.ai_scoring.model_adapter import ModelAdapter
            adapter = ModelAdapter(ai_config)

            job_info = job_data.get("job_info", "") or job_row.job_info or ""
            prompt = f"""你是一位专业的招聘信息分析专家。请从以下岗位描述中提取必须的证书和技能要求。

## 岗位描述
{job_info}

## 任务
请提取：
1. **必须证书**：明确要求必须持有的证书（如"电工证"、"消防证"、"驾驶证"等）
2. **必须技能**：明确要求必须掌握的技能（如"安全管理"、"设备操作"等）

**注意**：
- 只提取明确的"必须"要求，不要提取"优先考虑"、"加分项"等
- 如果没有明确要求，返回空数组
- 证书和技能请用简洁的词语

## 返回格式
请严格按以下JSON格式返回（不要添加markdown标记）：
{{
  "certificates": ["证书1", "证书2"],
  "skills": ["技能1", "技能2"]
}}"""

            import json
            response = adapter.call_model(prompt, temperature=0.1, max_tokens=500)
            content = response.strip()
            if content.startswith("```"):
                content = re.sub(r"^```(?:json)?\s*", "", content)
                content = re.sub(r"\s*```$", "", content)
            extracted = json.loads(content)
            certs = extracted.get("certificates", [])
            skills = extracted.get("skills", [])
            if certs:
                rule["ai_required_checks"]["certificates"] = {"enabled": True, "items": certs}
            if skills:
                rule["ai_required_checks"]["skills"] = {"enabled": True, "items": skills}
        except Exception as e:
            logging.getLogger("jobfilter.settings").warning(f"AI auto-extract failed: {e}")

    return {"code": 0, "message": "success", "data": rule}
