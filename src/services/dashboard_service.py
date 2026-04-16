from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from datetime import datetime, timezone

from src.infrastructure.database import Resume, Job, Greeting


class DashboardService:
    def __init__(self, db: Session):
        self.db = db

    def get_dashboard_stats(self) -> Dict[str, Any]:
        total_resumes = self.db.query(func.count(Resume.id)).scalar() or 0
        total_jobs = self.db.query(func.count(Job.id)).scalar() or 0
        total_greetings = self.db.query(func.count(Greeting.id)).scalar() or 0
        today = datetime.now(timezone.utc).replace(tzinfo=None).date()
        today_resumes = self.db.query(func.count(Resume.id)).filter(
            func.date(Resume.created_at) == today
        ).scalar() or 0
        today_greetings = self.db.query(func.count(Greeting.id)).filter(
            func.date(Greeting.created_at) == today
        ).scalar() or 0

        ai_scored = self.db.query(func.count(Resume.id)).filter(
            Resume.ai_score["enabled"].as_boolean() == True  # noqa: E712
        ).scalar() or 0

        sys_avg = 0
        sys_scores = self.db.execute(text(
            "SELECT avg(json_extract(score, '$.total_score')) FROM resumes "
            "WHERE json_extract(score, '$.total_score') IS NOT NULL"
        )).scalar()
        if sys_scores:
            sys_avg = round(float(sys_scores), 1)

        ai_avg = 0
        ai_scores = self.db.execute(text(
            "SELECT avg(json_extract(ai_score, '$.total_score')) FROM resumes "
            "WHERE json_extract(ai_score, '$.total_score') IS NOT NULL"
        )).scalar()
        if ai_scores:
            ai_avg = round(float(ai_scores), 1)

        sys_matched = self.db.query(func.count(Resume.id)).filter(
            Resume.score["grade"].as_string().in_(["S", "A", "B"])
        ).scalar() or 0

        ai_matched = self.db.query(func.count(Resume.id)).filter(
            Resume.ai_score["grade"].as_string().in_(["S", "A", "B"])
        ).scalar() or 0

        sys_grade_dist = {}
        rows = self.db.execute(text(
            "SELECT json_extract(score, '$.grade'), count(*) FROM resumes "
            "WHERE json_extract(score, '$.grade') IS NOT NULL "
            "GROUP BY json_extract(score, '$.grade')"
        )).fetchall()
        for grade, count in rows:
            if grade:
                sys_grade_dist[grade] = count

        ai_grade_dist = {}
        rows2 = self.db.execute(text(
            "SELECT json_extract(ai_score, '$.grade'), count(*) FROM resumes "
            "WHERE json_extract(ai_score, '$.grade') IS NOT NULL "
            "GROUP BY json_extract(ai_score, '$.grade')"
        )).fetchall()
        for grade, count in rows2:
            if grade:
                ai_grade_dist[grade] = count

        top_jobs = []
        job_rows = (
            self.db.query(Job.job_id, Job.job_name, func.count(Resume.id).label("cnt"))
            .outerjoin(Resume, Job.job_id == Resume.job_id)
            .group_by(Job.job_id, Job.job_name)
            .order_by(func.count(Resume.id).desc())
            .limit(10)
            .all()
        )
        for job_id, job_name, cnt in job_rows:
            matched = self.db.query(func.count(Resume.id)).filter(
                Resume.job_id == job_id,
                Resume.score["grade"].as_string().in_(["S", "A", "B"])
            ).scalar() or 0
            ai_matched_job = self.db.query(func.count(Resume.id)).filter(
                Resume.job_id == job_id,
                Resume.ai_score["grade"].as_string().in_(["S", "A", "B"])
            ).scalar() or 0
            top_jobs.append({
                "job_id": job_id,
                "job_name": job_name,
                "resume_count": cnt,
                "matched_count": matched,
                "ai_matched_count": ai_matched_job,
            })

        today_jobs = self.db.query(func.count(Job.id)).filter(
            func.date(Job.created_at) == today
        ).scalar() or 0

        return {
            "total_resumes": total_resumes,
            "total_jobs": total_jobs,
            "total_greetings": total_greetings,
            "today_resumes": today_resumes,
            "today_jobs": today_jobs,
            "today_greetings": today_greetings,
            "ai_scored": ai_scored,
            "sys_avg_score": sys_avg,
            "ai_avg_score": ai_avg,
            "sys_matched": sys_matched,
            "ai_matched": ai_matched,
            "sys_grade_distribution": sys_grade_dist,
            "ai_grade_distribution": ai_grade_dist,
            "top_jobs": top_jobs,
        }
