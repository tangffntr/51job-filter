from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


class ResumeBase(BaseModel):
    encrypt_user_id: str
    user_name: Optional[str] = ""
    sex: Optional[str] = ""
    age: Optional[int] = 0
    work_year: Optional[str] = ""
    degree: Optional[str] = ""
    school: Optional[str] = ""
    major: Optional[str] = ""
    area: Optional[str] = ""
    expect_area: Optional[str] = ""
    expect_func: Optional[str] = ""
    expect_salary: Optional[str] = ""
    recent_company: Optional[str] = ""
    recent_position: Optional[str] = ""
    recent_industry: Optional[str] = ""
    skills: Optional[List[str]] = []
    labels: Optional[List[str]] = []
    is_active: Optional[str] = ""
    raw_data: Optional[Dict[str, Any]] = {}


class ResumeScore(BaseModel):
    job_title_score: float = 0
    job_title_analysis: str = ""
    work_exp_score: float = 0
    work_exp_analysis: str = ""
    skills_score: float = 0
    skills_analysis: str = ""
    degree_score: float = 0
    degree_analysis: str = ""
    salary_score: float = 0
    salary_analysis: str = ""
    location_score: float = 0
    location_analysis: str = ""
    age_score: float = 0
    age_analysis: str = ""
    total_score: float = 0
    grade: str = "D"
    grade_desc: str = ""
    mismatch_reasons: List[str] = []


class ResumeCreate(ResumeBase):
    job_id: Optional[str] = None
    job_name: Optional[str] = ""
    source: Optional[str] = "recommend"
    page_no: Optional[int] = 1
    score: Optional[ResumeScore] = None


class ResumeResponse(ResumeBase):
    id: int
    job_id: Optional[str] = None
    job_name: Optional[str] = ""
    source: Optional[str] = ""
    score: Optional[ResumeScore] = None
    greeted: bool = False
    greeting_time: Optional[str] = None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class JobBase(BaseModel):
    job_id: Optional[str] = ""
    job_name: str
    co_name: Optional[str] = ""
    func_type: Optional[str] = ""
    func_code: Optional[str] = ""
    work_area: Optional[str] = ""
    degree_from: Optional[str] = ""
    work_year: Optional[str] = ""
    salary_from: Optional[float] = 0
    salary_to: Optional[float] = 0
    age_from: Optional[int] = 0
    age_to: Optional[int] = 0
    job_info: Optional[str] = ""
    raw_data: Optional[Dict[str, Any]] = {}


class JobCreate(JobBase):
    pass


class JobResponse(JobBase):
    id: int
    resume_count: int = 0
    matched_count: int = 0
    greeted_count: int = 0
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class GreetingRecord(BaseModel):
    encrypt_user_id: str
    user_name: Optional[str] = ""
    job_id: Optional[str] = ""
    job_name: Optional[str] = ""
    message: str
    status: str = "success"
    greeting_time: Optional[str] = None
    resume_snapshot: Optional[Dict[str, Any]] = None


class GreetingResponse(GreetingRecord):
    id: int
    created_at: str

    model_config = {"from_attributes": True}


class DashboardStats(BaseModel):
    total_resumes: int = 0
    total_jobs: int = 0
    total_greetings: int = 0
    today_resumes: int = 0
    today_greetings: int = 0
    grade_distribution: Dict[str, int] = {}
    top_jobs: List[Dict[str, Any]] = []


class ScoringRule(BaseModel):
    id: str
    name: str
    weight: float
    max_score: float
    enabled: bool = True
    params: Dict[str, Any] = {}


class BatchResumeRequest(BaseModel):
    resumes: List[dict]
    job_id: Optional[str] = None
    job_name: Optional[str] = ""
    source: Optional[str] = "recommend"


class SettingsUpdate(BaseModel):
    backend_url: Optional[str] = "http://localhost:8000"
    scoring_rules: Optional[Dict[str, Any]] = None
    mandatory_rules: Optional[Dict[str, Any]] = None
    greeting_message: Optional[str] = ""
    auto_scoring: Optional[bool] = True
