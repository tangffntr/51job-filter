from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List
from datetime import datetime

from src.api.dependencies import get_resume_service, get_export_service
from src.services.resume_service import ResumeService
from src.domain.models.schemas import BatchResumeRequest

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


def _prepare_resume_data(raw: dict, job_id: str = "", job_name: str = "", source: str = "recommend") -> dict:
    data = dict(raw)
    data.setdefault("job_id", job_id)
    data.setdefault("job_name", job_name)
    data.setdefault("source", source)
    return data


@router.post("/batch")
def batch_create_resumes(
    request: BatchResumeRequest,
    service: ResumeService = Depends(get_resume_service),
):
    prepared = [_prepare_resume_data(r, request.job_id, request.job_name, request.source) for r in request.resumes]
    result = service.batch_create_resumes(prepared)
    return {"code": 0, "message": "success", "data": result}


@router.post("/re-score")
def re_score_resumes(
    job_id: Optional[str] = Query(None),
    service: ResumeService = Depends(get_resume_service),
):
    scored = service.re_score_all(job_id)
    return {"code": 0, "message": "success", "data": {"scored": scored}}


@router.post("/ai-score-batch")
def ai_score_batch(
    data: dict,
    service: ResumeService = Depends(get_resume_service),
):
    from datetime import datetime, timezone
    from collections import defaultdict
    from src.infrastructure.database import Resume, Setting
    from src.services.ai_scoring import AIScorer
    from src.services.scoring_service import _load_rules

    resume_ids = data.get("resume_ids", [])
    if not resume_ids:
        raise HTTPException(status_code=400, detail="resume_ids is required")

    db = service.db
    rows = db.query(Resume).filter(Resume.id.in_(resume_ids)).all()
    if not rows:
        raise HTTPException(status_code=404, detail="No resumes found")

    ai_setting = db.query(Setting).filter(Setting.key == "ai_config").first()
    ai_config = ai_setting.value if ai_setting else {}
    if not ai_config:
        scoring_setting = db.query(Setting).filter(Setting.key == "scoring_rules").first()
        if scoring_setting and scoring_setting.value:
            ai_config = scoring_setting.value.get("ai_config", {})

    if not ai_config.get("enabled"):
        raise HTTPException(status_code=400, detail="AI评分未启用，请在系统设置中开启")
    if not ai_config.get("api_key"):
        raise HTTPException(status_code=400, detail="API Key未配置")

    rules = _load_rules(db)
    scorer = AIScorer(ai_config, rules)

    by_job = defaultdict(list)
    for r in rows:
        by_job[r.job_id].append(r)

    total_scored = 0
    errors = []

    for job_id, resume_rows in by_job.items():
        from src.services.job_service import JobService
        job_svc = JobService(db)
        job_row = job_svc.get_job_by_external_id(job_id)
        if not job_row:
            errors.append(f"岗位{job_id}未找到")
            continue

        job_data = job_row.raw_data or {}
        if job_data.get('data') and isinstance(job_data['data'], dict):
            job_data = job_data['data']
        if not job_data.get('job_name'):
            job_keywords_raw = job_row.job_keywords or ""
            job_data = {
                "job_name": job_row.job_name or "",
                "func_type": [{"code": job_row.func_code or "", "value": job_row.func_type or ""}],
                "work_area": {"code": "", "value": job_row.work_area or ""},
                "degree_from": {"code": "", "value": job_row.degree_from or ""},
                "work_year": {"code": "", "value": job_row.work_year or ""},
                "salary_from": job_row.salary_from or 0,
                "salary_to": job_row.salary_to or 0,
                "age_from": job_row.age_from or 0,
                "age_to": job_row.age_to or 0,
                "job_info": job_row.job_info or "",
                "job_keywords": job_keywords_raw.split(",") if job_keywords_raw else [],
            }

        resume_dicts = []
        id_map = {}
        for r in resume_rows:
            rd = {
                "id": r.id,
                "encrypt_user_id": r.encrypt_user_id,
                "raw_data": r.raw_data or {},
            }
            resume_dicts.append(rd)
            id_map[r.encrypt_user_id] = r

        mandatory_rule = None
        mandatory_setting = db.query(Setting).filter(Setting.key == "mandatory_rules").first()
        if mandatory_setting and mandatory_setting.value:
            job_rule = mandatory_setting.value.get(job_id)
            if job_rule and job_rule.get("enabled"):
                mandatory_rule = job_rule

        try:
            results = scorer.score_batch(resume_dicts, job_data, rules, mandatory_rule)
        except Exception as e:
            errors.append(f"岗位{job_id}评分失败: {str(e)}")
            continue

        for r in results:
            resume_id = r.get("resume_id") or r.get("encrypt_user_id")
            if not resume_id or resume_id not in id_map:
                continue
            row = id_map[resume_id]
            row.ai_score = r
            row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            total_scored += 1

    db.commit()

    return {
        "code": 0,
        "message": "success",
        "data": {
            "total": len(rows),
            "scored": total_scored,
            "errors": errors,
        },
    }


@router.get("")
def list_resumes(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    job_id: Optional[str] = Query(None),
    grade: Optional[str] = Query(None),
    grade_source: str = Query("system"),
    keyword: Optional[str] = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    active_type: Optional[str] = Query(None),
    created_after: Optional[str] = Query(None),
    service: ResumeService = Depends(get_resume_service),
):
    after_dt = None
    if created_after:
        try:
            after_dt = datetime.fromisoformat(created_after)
        except ValueError:
            pass
    result = service.get_resumes(
        page=page, page_size=page_size, job_id=job_id,
        grade=grade, grade_source=grade_source, keyword=keyword,
        sort_by=sort_by, sort_order=sort_order,
        active_type=active_type, created_after=after_dt,
    )
    return {"code": 0, "message": "success", "data": result}


@router.get("/stats")
def get_resume_stats(service: ResumeService = Depends(get_resume_service)):
    return {"code": 0, "message": "success", "data": service.get_resume_stats()}


@router.get("/export")
def export_resumes(
    job_id: Optional[str] = Query(None),
    service: ResumeService = Depends(get_resume_service),
    export_svc: dict = Depends(get_export_service),
):
    page_size = 10000
    result = service.get_resumes(page=1, page_size=page_size, job_id=job_id)
    job_name = job_id or "all"
    return export_svc["export_resumes"](result["items"], job_name)


@router.get("/{resume_id}")
def get_resume(resume_id: int, service: ResumeService = Depends(get_resume_service)):
    resume = service.get_resume(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return {"code": 0, "message": "success", "data": resume}


@router.delete("/{resume_id}")
def delete_resume(resume_id: int, service: ResumeService = Depends(get_resume_service)):
    if not service.delete_resume(resume_id):
        raise HTTPException(status_code=404, detail="Resume not found")
    return {"code": 0, "message": "success"}


@router.post("/{resume_id}/score")
def recalculate_score(resume_id: int, service: ResumeService = Depends(get_resume_service)):
    result = service.recalculate_score(resume_id)
    if not result:
        raise HTTPException(status_code=404, detail="Resume not found or missing data")
    return {"code": 0, "message": "success", "data": result}


@router.post("/{resume_id}/re-score")
def re_score_single(
    resume_id: int,
    service: ResumeService = Depends(get_resume_service),
):
    result = service.recalculate_score(resume_id)
    if not result:
        raise HTTPException(status_code=404, detail="Resume not found or missing data")
    return {"code": 0, "message": "success", "data": result}
