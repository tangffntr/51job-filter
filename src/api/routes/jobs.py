from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional

from src.api.dependencies import get_job_service
from src.services.job_service import JobService

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("")
def create_job(
    job_data: dict,
    service: JobService = Depends(get_job_service),
):
    result = service.create_job(job_data)
    return {"code": 0, "message": "success", "data": result}


@router.get("")
def list_jobs(service: JobService = Depends(get_job_service)):
    jobs = service.get_jobs()
    return {"code": 0, "message": "success", "data": jobs}


@router.get("/{job_id}")
def get_job(job_id: int, service: JobService = Depends(get_job_service)):
    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"code": 0, "message": "success", "data": job}


@router.put("/{job_id}")
def update_job(
    job_id: int,
    job_data: dict,
    service: JobService = Depends(get_job_service),
):
    result = service.update_job(job_id, job_data)
    if not result:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"code": 0, "message": "success", "data": result}


@router.delete("/{job_id}")
def delete_job(job_id: int, service: JobService = Depends(get_job_service)):
    if not service.delete_job(job_id):
        raise HTTPException(status_code=404, detail="Job not found")
    return {"code": 0, "message": "success"}


@router.get("/{job_id}/resumes")
def get_job_resumes(
    job_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: JobService = Depends(get_job_service),
):
    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    from src.api.dependencies import get_resume_service
    from src.services.resume_service import ResumeService
    resume_svc = ResumeService(service.db)
    result = resume_svc.get_resumes(page=page, page_size=page_size, job_id=job["job_id"])
    return {"code": 0, "message": "success", "data": result}


@router.post("/{job_id}/ai-score")
def ai_score_job(
    job_id: int,
    service: JobService = Depends(get_job_service),
):
    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    from src.services.ai_scoring import AIScorer
    from src.services.resume_service import ResumeService
    from src.infrastructure.database import Setting, Resume
    from src.services.scoring_service import _load_rules

    setting = service.db.query(Setting).filter(Setting.key == "ai_config").first()
    ai_config = setting.value if setting else {}

    if not ai_config.get("enabled"):
        raise HTTPException(status_code=400, detail="AI评分未启用")
    if not ai_config.get("api_key"):
        raise HTTPException(status_code=400, detail="API Key未配置")

    resume_svc = ResumeService(service.db)
    rules = _load_rules(service.db)
    all_resumes = resume_svc.get_resumes(page=1, page_size=1000, job_id=job["job_id"])
    resumes = all_resumes["items"]

    if not resumes:
        raise HTTPException(status_code=404, detail="该岗位下没有简历")

    scorer = AIScorer(ai_config, rules)

    job_data = job.get("raw_data") or {}
    if job_data.get('data') and isinstance(job_data['data'], dict):
        job_data = job_data['data']
    if not job_data.get('job_name'):
        job_keywords_raw = job.get("job_keywords", "") or ""
        job_data = {
            "job_name": job.get("job_name", ""),
            "func_type": [{"code": job.get("func_code", ""), "value": job.get("func_type", "")}],
            "work_area": {"code": "", "value": job.get("work_area", "")},
            "degree_from": {"code": "", "value": job.get("degree_from", "")},
            "work_year": {"code": "", "value": job.get("work_year", "")},
            "salary_from": job.get("salary_from", 0),
            "salary_to": job.get("salary_to", 0),
            "age_from": job.get("age_from", 0),
            "age_to": job.get("age_to", 0),
            "job_info": job.get("job_info", ""),
            "job_keywords": job_keywords_raw.split(",") if job_keywords_raw else [],
        }

    results = scorer.score_batch(resumes, job_data, rules)

    saved = 0
    for r in results:
        resume_id = r.get("resume_id") or r.get("encrypt_user_id")
        if not resume_id:
            continue
        resume_row = service.db.query(Resume).filter(
            Resume.encrypt_user_id == resume_id,
            Resume.job_id == job["job_id"]
        ).first()
        if resume_row:
            resume_row.ai_score = r
            resume_row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            saved += 1

    service.db.commit()

    return {"code": 0, "message": "success", "data": {"total": len(resumes), "scored": saved}}


@router.post("/{job_id}/re-score")
def re_score_job(
    job_id: int,
    service: JobService = Depends(get_job_service),
):
    from src.services.scoring_service import re_score_resumes

    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    scored = re_score_resumes(service.db, job_id=job["job_id"])
    return {"code": 0, "message": "success", "data": {"scored": scored}}
