from app.models import Application, Job, User
from app.schemas import (
    ApplicationOut,
    CompanyOut,
    JobOut,
    JobSummaryOut,
    TimelineEventOut,
    UserOut,
)
from app.services.matching import match_score, profile_strength


def company_out(job: Job) -> CompanyOut:
    return CompanyOut.model_validate(job.company)


def job_out(job: Job, user: User) -> JobOut:
    return JobOut(
        id=job.id,
        title=job.title,
        company=company_out(job),
        location=job.location,
        work_mode=job.work_mode,
        type=job.employment_type,
        level=job.level,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        match_score=match_score(user.skills, job),
        tags=job.tags,
        description=job.description,
        responsibilities=job.responsibilities,
        requirements=job.requirements,
        perks=job.perks,
        posted_at=job.posted_at,
        applicants=job.applicants,
        featured=job.featured,
    )


def job_summary_out(job: Job, user: User) -> JobSummaryOut:
    return JobSummaryOut(
        id=job.id,
        title=job.title,
        company=company_out(job),
        location=job.location,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        match_score=match_score(user.skills, job),
    )


def application_out(application: Application, user: User) -> ApplicationOut:
    return ApplicationOut(
        id=application.id,
        job=job_summary_out(application.job, user),
        stage=application.stage,
        applied_at=application.applied_at,
        next_step=application.next_step,
        notes=application.notes,
        version=application.version,
        timeline=[
            TimelineEventOut(label=e.label, date=e.occurred_at, kind=e.kind)
            for e in application.events
        ],
    )


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        name=user.name,
        title=user.title,
        location=user.location,
        skills=user.skills,
        desired_roles=user.desired_roles,
        profile_strength=profile_strength(
            user.name, user.title, user.location, user.skills, user.desired_roles
        ),
        is_demo=user.is_demo,
    )
