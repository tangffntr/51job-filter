from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone

from src.infrastructure.database import Greeting


class GreetingService:
    def __init__(self, db: Session):
        self.db = db

    def create_greeting(self, greeting_data: dict) -> Dict[str, Any]:
        g = Greeting(**{k: v for k, v in greeting_data.items() if hasattr(Greeting, k)})
        g.created_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if not g.greeting_time:
            g.greeting_time = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
        self.db.add(g)
        self.db.commit()
        self.db.refresh(g)
        from src.infrastructure.database import Resume
        resume = self.db.query(Resume).filter(
            Resume.encrypt_user_id == g.encrypt_user_id,
            Resume.job_id == g.job_id,
        ).first()
        if resume:
            resume.greeted = True
            resume.greeting_time = g.greeting_time
        self.db.commit()
        return self._to_dict(g)

    def get_greetings(
        self,
        job_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        query = self.db.query(Greeting)
        if job_id:
            query = query.filter(Greeting.job_id == job_id)
        total = query.count()
        items = query.order_by(Greeting.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [self._to_dict(g) for g in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size if page_size > 0 else 0,
        }

    def get_greeting_stats(self) -> Dict[str, Any]:
        total = self.db.query(func.count(Greeting.id)).scalar() or 0
        today = datetime.now(timezone.utc).replace(tzinfo=None).date()
        today_count = self.db.query(func.count(Greeting.id)).filter(
            func.date(Greeting.created_at) == today
        ).scalar() or 0
        return {"total": total, "today_count": today_count}

    @staticmethod
    def _to_dict(g: Greeting) -> dict:
        return {
            "id": g.id,
            "encrypt_user_id": g.encrypt_user_id,
            "user_name": g.user_name,
            "job_id": g.job_id,
            "job_name": g.job_name,
            "message": g.message,
            "status": g.status,
            "greeting_time": g.greeting_time,
            "resume_snapshot": g.resume_snapshot or {},
            "created_at": g.created_at.isoformat() if g.created_at else None,
        }
