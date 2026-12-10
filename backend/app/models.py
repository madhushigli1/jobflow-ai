import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Stage(StrEnum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"


class EventKind(StrEnum):
    SAVED = "saved"
    APPLIED = "applied"
    SCREEN = "screen"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"
    NOTE = "note"


STAGE_VALUES = ", ".join(f"'{s.value}'" for s in Stage)
EVENT_KIND_VALUES = ", ".join(f"'{k.value}'" for k in EventKind)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(String(120), default="")
    location: Mapped[str] = mapped_column(String(120), default="")
    skills: Mapped[list[str]] = mapped_column(ARRAY(String(60)), default=list)
    desired_roles: Mapped[list[str]] = mapped_column(ARRAY(String(120)), default=list)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_users_demo_created", "is_demo", "created_at"),)


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    logo: Mapped[str] = mapped_column(String(8))
    brand: Mapped[str] = mapped_column(String(120))
    size: Mapped[str] = mapped_column(String(40))
    industry: Mapped[str] = mapped_column(String(80))


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"))
    title: Mapped[str] = mapped_column(String(160))
    location: Mapped[str] = mapped_column(String(120))
    work_mode: Mapped[str] = mapped_column(String(20))
    employment_type: Mapped[str] = mapped_column(String(20))
    level: Mapped[str] = mapped_column(String(20))
    salary_min: Mapped[int] = mapped_column(Integer)
    salary_max: Mapped[int] = mapped_column(Integer)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(60)), default=list)
    description: Mapped[str] = mapped_column(Text)
    responsibilities: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    requirements: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    perks: Mapped[list[str]] = mapped_column(ARRAY(String(120)), default=list)
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    applicants: Mapped[int] = mapped_column(Integer, default=0)
    featured: Mapped[bool] = mapped_column(Boolean, default=False)

    company: Mapped[Company] = relationship(lazy="joined")

    __table_args__ = (
        CheckConstraint("work_mode IN ('Remote', 'Hybrid', 'On-site')", name="ck_jobs_work_mode"),
        CheckConstraint("salary_min <= salary_max", name="ck_jobs_salary_range"),
        Index("ix_jobs_posted_at", "posted_at"),
        Index("ix_jobs_salary_max", "salary_max"),
    )


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    stage: Mapped[str] = mapped_column(String(20))
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    next_step: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    job: Mapped[Job] = relationship(lazy="joined")
    events: Mapped[list["ApplicationEvent"]] = relationship(
        lazy="selectin",
        order_by="ApplicationEvent.occurred_at",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_applications_user_job"),
        CheckConstraint(f"stage IN ({STAGE_VALUES})", name="ck_applications_stage"),
        Index("ix_applications_user_stage", "user_id", "stage"),
    )


class ApplicationEvent(Base):
    __tablename__ = "application_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    application_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(String(20))
    label: Mapped[str] = mapped_column(String(120))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        CheckConstraint(f"kind IN ({EVENT_KIND_VALUES})", name="ck_application_events_kind"),
        Index("ix_application_events_application", "application_id", "occurred_at"),
    )


class AiGeneration(Base):
    __tablename__ = "ai_generations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    feature: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(60))
    used_fallback: Mapped[bool] = mapped_column(Boolean)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_ai_generations_user_created", "user_id", "created_at"),)
