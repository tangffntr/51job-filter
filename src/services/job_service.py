from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone

from src.infrastructure.database import Job


class JobService:
    def __init__(self, db: Session):
        self.db = db

    def get_jobs(self) -> List[Dict[str, Any]]:
        from src.infrastructure.database import Resume
        jobs = self.db.query(Job).order_by(Job.created_at.desc()).all()
        result = []
        for j in jobs:
            d = self._to_dict(j)
            d["resume_count"] = self.db.query(func.count(Resume.id)).filter(Resume.job_id == j.job_id).scalar() or 0
            d["matched_count"] = self.db.query(func.count(Resume.id)).filter(
                Resume.job_id == j.job_id,
                Resume.score["grade"].as_string().in_(["S", "A", "B"])
            ).scalar() or 0
            d["greeted_count"] = self.db.query(func.count(Resume.id)).filter(
                Resume.job_id == j.job_id,
                Resume.greeted == True
            ).scalar() or 0
            result.append(d)
        return result

    def get_job(self, job_id: int) -> Optional[Dict[str, Any]]:
        j = self.db.query(Job).filter(Job.id == job_id).first()
        if not j:
            return None
        d = self._to_dict(j)
        from src.infrastructure.database import Resume
        d["resume_count"] = self.db.query(func.count(Resume.id)).filter(Resume.job_id == j.job_id).scalar() or 0
        d["matched_count"] = self.db.query(func.count(Resume.id)).filter(
            Resume.job_id == j.job_id,
            Resume.score["grade"].as_string().in_(["S", "A", "B"])
        ).scalar() or 0
        d["greeted_count"] = self.db.query(func.count(Resume.id)).filter(
            Resume.job_id == j.job_id,
            Resume.greeted == True
        ).scalar() or 0
        return d

    def get_job_by_external_id(self, external_id: str) -> Optional[Job]:
        return self.db.query(Job).filter(Job.job_id == external_id).first()

    def create_job(self, job_data: dict) -> Dict[str, Any]:
        existing = self.get_job_by_external_id(job_data.get("job_id", ""))
        if existing:
            return self._to_dict(existing)
        raw = job_data.get("raw_data") or {}
        if raw:
            job_data.setdefault("job_welfare", raw.get("job_welfare", ""))
            job_data.setdefault("job_keywords", raw.get("job_keywords", ""))
            job_data.setdefault("work_address", raw.get("work_address", ""))
            job_data.setdefault("new_salary", raw.get("new_salary", ""))
            job_data.setdefault("salary_factor", raw.get("salay_factor", ""))
            job_data.setdefault("chat_hruid", raw.get("chat_hruid", ""))
            job_data.setdefault("job_status", raw.get("job_status", ""))
            term = raw.get("term")
            if isinstance(term, dict):
                job_data.setdefault("term_type", term.get("value", ""))
            elif isinstance(term, str):
                job_data.setdefault("term_type", term)
            job_data.setdefault("uuid", raw.get("uuid", ""))
            job_data.setdefault("pskill_detail", raw.get("pskill_code_detail", []))
            job_data.setdefault("job_welf_detail", raw.get("job_welf_code_detail", []))
        j = Job(**{k: v for k, v in job_data.items() if hasattr(Job, k)})
        j.created_at = datetime.now(timezone.utc).replace(tzinfo=None)
        j.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.db.add(j)
        self.db.commit()
        self.db.refresh(j)
        return self._to_dict(j)

    def update_job(self, job_id: int, data: dict) -> Optional[Dict[str, Any]]:
        j = self.db.query(Job).filter(Job.id == job_id).first()
        if not j:
            return None
        for k, v in data.items():
            if hasattr(j, k):
                setattr(j, k, v)
        j.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.db.commit()
        self.db.refresh(j)
        return self._to_dict(j)

    def delete_job(self, job_id: int) -> bool:
        j = self.db.query(Job).filter(Job.id == job_id).first()
        if j:
            from src.infrastructure.database import Resume
            self.db.query(Resume).filter(Resume.job_id == j.job_id).delete()
            self.db.delete(j)
            self.db.commit()
            return True
        return False

    @staticmethod
    def _to_dict(j: Job) -> dict:
        return {
            "id": j.id,
            "job_id": j.job_id,
            "job_name": j.job_name,
            "co_name": j.co_name,
            "func_type": j.func_type,
            "func_code": j.func_code,
            "work_area": j.work_area,
            "degree_from": j.degree_from,
            "work_year": j.work_year,
            "salary_from": j.salary_from,
            "salary_to": j.salary_to,
            "age_from": j.age_from,
            "age_to": j.age_to,
            "job_info": j.job_info,
            "job_welfare": j.job_welfare,
            "job_keywords": j.job_keywords,
            "work_address": j.work_address,
            "new_salary": j.new_salary,
            "salary_factor": j.salary_factor,
            "chat_hruid": j.chat_hruid,
            "job_status": j.job_status,
            "term_type": j.term_type,
            "uuid": j.uuid,
            "pskill_detail": j.pskill_detail or [],
            "job_welf_detail": j.job_welf_detail or [],
            "raw_data": j.raw_data or {},
            "created_at": j.created_at.isoformat() if j.created_at else None,
            "updated_at": j.updated_at.isoformat() if j.updated_at else None,
        }
