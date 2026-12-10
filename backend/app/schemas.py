import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pydantic.alias_generators import to_camel

from app.models import Stage

WorkMode = Literal["Remote", "Hybrid", "On-site"]
EmploymentType = Literal["Full-time", "Part-time", "Contract", "Internship"]
Level = Literal["Junior", "Mid", "Senior", "Staff", "Lead"]
JobSort = Literal["match", "recent", "salary"]
Tone = Literal["Professional", "Friendly", "Bold"]


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class Meta(ApiModel):
    total: int
    page: int
    page_size: int


class CompanyOut(ApiModel):
    name: str
    logo: str
    brand: str
    size: str
    industry: str


class JobSummaryOut(ApiModel):
    id: str
    title: str
    company: CompanyOut
    location: str
    salary_min: int
    salary_max: int
    match_score: int


class JobOut(JobSummaryOut):
    work_mode: WorkMode
    type: EmploymentType
    level: Level
    tags: list[str]
    description: str
    responsibilities: list[str]
    requirements: list[str]
    perks: list[str]
    posted_at: datetime
    applicants: int
    featured: bool


class JobDetailOut(JobOut):
    application: "ApplicationRef | None" = None


class JobListOut(ApiModel):
    data: list[JobOut]
    meta: Meta


class ApplicationRef(ApiModel):
    id: uuid.UUID
    stage: Stage
    version: int


class TimelineEventOut(ApiModel):
    label: str
    date: datetime
    kind: str


class ApplicationOut(ApiModel):
    id: uuid.UUID
    job: JobSummaryOut
    stage: Stage
    applied_at: datetime
    next_step: str | None
    notes: str | None
    version: int
    timeline: list[TimelineEventOut]


class ApplicationListOut(ApiModel):
    data: list[ApplicationOut]
    meta: Meta


class ApplicationCreate(ApiModel):
    job_id: str = Field(min_length=1, max_length=60)
    stage: Literal[Stage.SAVED, Stage.APPLIED] = Stage.APPLIED


class ApplicationUpdate(ApiModel):
    version: int = Field(ge=1)
    stage: Stage | None = None
    next_step: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=5000)


class UserOut(ApiModel):
    id: uuid.UUID
    email: str
    name: str
    title: str
    location: str
    skills: list[str]
    desired_roles: list[str]
    profile_strength: int
    is_demo: bool


class UserUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    title: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=120)
    skills: list[str] | None = Field(default=None, max_length=30)
    desired_roles: list[str] | None = Field(default=None, max_length=10)


class SignupIn(ApiModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=120)


class LoginIn(ApiModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class WeeklyPoint(ApiModel):
    week: str
    applications: int
    interviews: int


class LabelValue(ApiModel):
    label: str
    value: int


class FunnelStep(ApiModel):
    stage: str
    value: int


class Totals(ApiModel):
    applications: int
    interviews: int
    offers: int
    rejected: int


class TopMatch(ApiModel):
    id: str
    title: str
    company: CompanyOut
    match_score: int


class AnalyticsOut(ApiModel):
    totals: Totals
    response_rate: int
    interview_rate: int
    offer_rate: int
    weekly: list[WeeklyPoint]
    funnel: list[FunnelStep]
    by_work_mode: list[LabelValue]
    top_matches: list[TopMatch]


class ResumeAnalysisIn(ApiModel):
    text: str = Field(min_length=50, max_length=20000)


class CategoryScore(BaseModel):
    label: str
    score: int = Field(ge=0, le=100)


class Suggestion(BaseModel):
    severity: Literal["high", "medium", "low"]
    text: str


class Keywords(BaseModel):
    matched: list[str]
    missing: list[str]


class ResumeAnalysis(BaseModel):
    score: int = Field(ge=0, le=100)
    categories: list[CategoryScore]
    suggestions: list[Suggestion]
    keywords: Keywords


class MatchIn(ApiModel):
    job_description: str = Field(min_length=50, max_length=20000)


class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100)
    matched: list[str]
    missing: list[str]
    summary: str


class AiResult[T](ApiModel):
    result: T
    source: Literal["claude", "fallback"]


class CoverLetterIn(ApiModel):
    job_id: str = Field(min_length=1, max_length=60)
    tone: Tone = "Professional"
    highlight: str = Field(default="", max_length=500)


JobDetailOut.model_rebuild()
