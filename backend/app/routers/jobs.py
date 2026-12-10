from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.deps import CurrentUser, SessionDep
from app.models import Job
from app.schemas import (
    ApplicationRef,
    EmploymentType,
    JobDetailOut,
    JobListOut,
    JobOut,
    JobSort,
    Level,
    Meta,
    WorkMode,
)
from app.services import applications as application_service
from app.services.jobs import JobQuery, related_jobs, search_jobs
from app.services.serializers import job_out

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=JobListOut)
async def list_jobs(
    user: CurrentUser,
    session: SessionDep,
    search: Annotated[str, Query(max_length=100)] = "",
    work_mode: Annotated[list[WorkMode] | None, Query(alias="workMode")] = None,
    employment_type: Annotated[list[EmploymentType] | None, Query(alias="type")] = None,
    level: Annotated[list[Level] | None, Query()] = None,
    min_salary: Annotated[int, Query(alias="minSalary", ge=0, le=10_000_000)] = 0,
    sort: JobSort = "match",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 50,
) -> JobListOut:
    query = JobQuery(
        search=search,
        work_mode=list(work_mode or []),
        employment_type=list(employment_type or []),
        level=list(level or []),
        min_salary=min_salary,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    jobs, total = await search_jobs(session, user, query)
    return JobListOut(
        data=[job_out(job, user) for job in jobs],
        meta=Meta(total=total, page=page, page_size=page_size),
    )


@router.get("/{job_id}", response_model=JobDetailOut)
async def get_job(job_id: str, user: CurrentUser, session: SessionDep) -> JobDetailOut:
    job = await session.get(Job, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    application = await application_service.get_for_job(session, user, job_id)
    return JobDetailOut(
        **job_out(job, user).model_dump(),
        application=ApplicationRef.model_validate(application) if application else None,
    )


@router.get("/{job_id}/related", response_model=list[JobOut])
async def get_related(job_id: str, user: CurrentUser, session: SessionDep) -> list[JobOut]:
    job = await session.get(Job, job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return [job_out(related, user) for related in await related_jobs(session, job)]
