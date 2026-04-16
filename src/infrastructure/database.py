from pathlib import Path
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from datetime import datetime, timezone

Base = declarative_base()


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    encrypt_user_id = Column(String(100), nullable=False, index=True)
    user_name = Column(String(100), default="")
    sex = Column(String(10), default="")
    age = Column(Integer, default=0)
    work_year = Column(String(50), default="")
    degree = Column(String(50), default="")
    school = Column(String(200), default="")
    major = Column(String(200), default="")
    area = Column(String(200), default="")
    expect_area = Column(String(200), default="")
    expect_func = Column(String(200), default="")
    expect_salary = Column(String(50), default="")
    recent_company = Column(String(200), default="")
    recent_position = Column(String(200), default="")
    recent_industry = Column(String(200), default="")
    skills = Column(JSON, default=list)
    labels = Column(JSON, default=list)
    is_active = Column(String(50), default="")
    work_experience = Column(JSON, default=list)
    education = Column(JSON, default=list)
    sex_str = Column(String(10), default="")
    pic_url = Column(String(500), default="")
    active_type = Column(String(50), default="")
    expect_salary_min = Column(Integer, default=0)
    expect_salary_max = Column(Integer, default=0)
    expect_area_code = Column(String(50), default="")
    expect_func_code = Column(String(50), default="")
    top_school = Column(String(200), default="")
    graduate_year = Column(String(10), default="")
    raw_data = Column(JSON, default=dict)

    job_id = Column(String(100), default="", index=True)
    job_name = Column(String(200), default="")
    source = Column(String(50), default="recommend")
    page_no = Column(Integer, default=1)

    score = Column(JSON, default=dict)
    ai_score = Column(JSON, default=dict)
    greeted = Column(Boolean, default=False)
    greeting_time = Column(String(50), default=None)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
                        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(100), default="", unique=True, index=True)
    job_name = Column(String(200), nullable=False)
    co_name = Column(String(200), default="")
    func_type = Column(String(200), default="")
    func_code = Column(String(50), default="")
    work_area = Column(String(200), default="")
    degree_from = Column(String(50), default="")
    work_year = Column(String(50), default="")
    salary_from = Column(Float, default=0)
    salary_to = Column(Float, default=0)
    age_from = Column(Integer, default=0)
    age_to = Column(Integer, default=0)
    job_info = Column(Text, default="")
    job_welfare = Column(String(500), default="")
    job_keywords = Column(String(500), default="")
    work_address = Column(String(200), default="")
    new_salary = Column(String(100), default="")
    salary_factor = Column(String(10), default="")
    chat_hruid = Column(String(50), default="")
    job_status = Column(String(20), default="")
    term_type = Column(String(20), default="")
    uuid = Column(String(100), default="")
    pskill_detail = Column(JSON, default=list)
    job_welf_detail = Column(JSON, default=list)
    raw_data = Column(JSON, default=dict)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
                        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class Greeting(Base):
    __tablename__ = "greetings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    encrypt_user_id = Column(String(100), nullable=False, index=True)
    user_name = Column(String(100), default="")
    job_id = Column(String(100), default="", index=True)
    job_name = Column(String(200), default="")
    message = Column(Text, nullable=False)
    status = Column(String(20), default="success")
    greeting_time = Column(String(50), default=None)
    resume_snapshot = Column(JSON, default=dict)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class GreetingQueue(Base):
    __tablename__ = "greeting_queue"

    id = Column(Integer, primary_key=True, autoincrement=True)
    encrypt_user_id = Column(String(100), nullable=False, index=True)
    user_name = Column(String(100), default="")
    job_id = Column(String(100), default="", index=True)
    job_name = Column(String(200), default="")
    message = Column(Text, default="")
    status = Column(String(20), default="pending", index=True)
    error_msg = Column(Text, default="")
    greeting_time = Column(String(50), default=None)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
                        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class Setting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(JSON, default=dict)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
                        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


def create_db_engine(db_url="sqlite:///./data/jobfilter.db"):
    if db_url.startswith("sqlite:///"):
        db_path = db_url.replace("sqlite:///", "", 1)
        if not db_path.startswith(":memory:"):
            db_dir = str(Path(db_path).parent)
            Path(db_dir).mkdir(parents=True, exist_ok=True)
    engine = create_engine(db_url, echo=False)
    Base.metadata.create_all(engine)
    return engine


def get_session_factory(engine):
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


from src.infrastructure.config import settings as _cfg

_engine_pool: dict = {}


def get_user_engine(user_id: int):
    if user_id not in _engine_pool:
        db_path = Path(_cfg.data_dir) / f"user_{user_id}.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        _engine_pool[user_id] = engine
    return _engine_pool[user_id]


def init_business_db(engine):
    Base.metadata.create_all(engine)
    from sqlalchemy.orm import Session as SaSession
    session = sessionmaker(bind=engine)()
    try:
        from src.services.settings_service import SettingsService
        svc = SettingsService(session)
        svc.init_defaults()
    finally:
        session.close()
