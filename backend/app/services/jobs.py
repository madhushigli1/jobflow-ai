from dataclasses import dataclass, field

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Job, User
from app.services.matching import match_score

MAX_CANDIDATES = 1000


@dataclass(frozen=True)
class JobQuery:
    search: str = ""
    work_mode: list[str] = field(default_factory=list)
    employment_type: list[str] = field(default_factory=list)
    level: list[str] = field(default_factory=list)
    min_salary: int = 0
    sort: str = "match"
    page: int = 1
    page_size: int = 50


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def build_filter(query: JobQuery) -> Select[tuple[Job]]:
    stmt = select(Job).join(Job.company)
    if term := query.search.strip():
        pattern = f"%{_escape_like(term)}%"
        stmt = stmt.where(
            or_(
                Job.title.ilike(pattern, escape="\\"),
                Company.name.ilike(pattern, escape="\\"),
                Job.location.ilike(pattern, escape="\\"),
                func.array_to_string(Job.tags, " ").ilike(pattern, escape="\\"),
            )
        )
    if query.work_mode:
        stmt = stmt.where(Job.work_mode.in_(query.work_mode))
    if query.employment_type:
        stmt = stmt.where(Job.employment_type.in_(query.employment_type))
    if query.level:
        stmt = stmt.where(Job.level.in_(query.level))
    if query.min_salary:
        stmt = stmt.where(Job.salary_max >= query.min_salary)
    return stmt


async def search_jobs(session: AsyncSession, user: User, query: JobQuery) -> tuple[list[Job], int]:
    stmt = build_filter(query)
    offset = (query.page - 1) * query.page_size

    if query.sort == "match":
        candidates = list((await session.scalars(stmt.limit(MAX_CANDIDATES))).unique())
        candidates.sort(key=lambda job: (-match_score(user.skills, job), job.id))
        return candidates[offset : offset + query.page_size], len(candidates)

    order = Job.posted_at.desc() if query.sort == "recent" else Job.salary_max.desc()
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = await session.scalars(stmt.order_by(order, Job.id).offset(offset).limit(query.page_size))
    return list(rows.unique()), total


async def related_jobs(session: AsyncSession, job: Job, limit: int = 3) -> list[Job]:
    stmt = (
        select(Job)
        .where(Job.id != job.id, Job.level == job.level)
        .order_by(Job.posted_at.desc())
        .limit(limit)
    )
    return list((await session.scalars(stmt)).unique())
