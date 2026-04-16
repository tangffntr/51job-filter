from typing import Generator
from fastapi import Depends
from sqlalchemy.orm import Session

from src.infrastructure.database import create_db_engine, get_session_factory
from src.infrastructure.config import settings
from src.services.scoring_service import score_resume, check_mandatory_filters
from src.services.resume_service import ResumeService
from src.services.job_service import JobService
from src.services.greeting_service import GreetingService
from src.services.settings_service import SettingsService
from src.services.dashboard_service import DashboardService
from src.services.export_service import export_resumes_to_excel, export_greetings_to_excel
from src.services.greeting_queue_service import GreetingQueueService

_engine = None
_SessionFactory = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_db_engine(settings.db_url)
    return _engine


def get_session_factory_instance():
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = get_session_factory(get_engine())
    return _SessionFactory


def get_db() -> Generator[Session, None, None]:
    factory = get_session_factory_instance()
    session = factory()
    try:
        yield session
    finally:
        session.close()


def get_scoring_service():
    return {"score_resume": score_resume, "check_mandatory_filters": check_mandatory_filters}


def get_resume_service(db: Session = Depends(get_db)) -> ResumeService:
    return ResumeService(db)


def get_job_service(db: Session = Depends(get_db)) -> JobService:
    return JobService(db)


def get_greeting_service(db: Session = Depends(get_db)) -> GreetingService:
    return GreetingService(db)


def get_settings_service(db: Session = Depends(get_db)) -> SettingsService:
    return SettingsService(db)


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


def get_greeting_queue_service(db: Session = Depends(get_db)) -> GreetingQueueService:
    return GreetingQueueService(db)


def get_export_service():
    return {"export_resumes": export_resumes_to_excel, "export_greetings": export_greetings_to_excel}
