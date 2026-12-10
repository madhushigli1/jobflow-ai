from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Application, ApplicationEvent, EventKind, Job, Stage, User, utcnow
from app.schemas import (
    AnalyticsOut,
    FunnelStep,
    LabelValue,
    TopMatch,
    Totals,
    WeeklyPoint,
)
from app.services.matching import match_score
from app.services.serializers import company_out

WEEKS = 8
WORK_MODES = ("Remote", "Hybrid", "On-site")


def _rate(part: int, whole: int) -> int:
    return round(part / whole * 100) if whole else 0


def week_start(moment: datetime) -> datetime:
    day = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return day - timedelta(days=day.weekday())


async def summary(session: AsyncSession, user: User) -> AnalyticsOut:
    stage_rows = await session.execute(
        select(Application.stage, func.count())
        .where(Application.user_id == user.id)
        .group_by(Application.stage)
    )
    by_stage = {stage: count for stage, count in stage_rows.all()}
    submitted = sum(count for stage, count in by_stage.items() if stage != Stage.SAVED)
    offers = by_stage.get(Stage.OFFER, 0)
    interviews = by_stage.get(Stage.INTERVIEW, 0) + offers
    rejected = by_stage.get(Stage.REJECTED, 0)

    first_week = week_start(utcnow()) - timedelta(weeks=WEEKS - 1)
    week = func.date_trunc("week", func.timezone("UTC", Application.applied_at))
    applied_rows = await session.execute(
        select(week, func.count())
        .where(
            Application.user_id == user.id,
            Application.stage != Stage.SAVED,
            Application.applied_at >= first_week,
        )
        .group_by(week)
    )
    event_week = func.date_trunc("week", func.timezone("UTC", ApplicationEvent.occurred_at))
    interview_rows = await session.execute(
        select(event_week, func.count())
        .join(Application, Application.id == ApplicationEvent.application_id)
        .where(
            Application.user_id == user.id,
            ApplicationEvent.kind == EventKind.INTERVIEW,
            ApplicationEvent.occurred_at >= first_week,
        )
        .group_by(event_week)
    )
    applied_by_week = {w.date(): c for w, c in applied_rows.all()}
    interviews_by_week = {w.date(): c for w, c in interview_rows.all()}
    weekly = []
    for offset in range(WEEKS):
        start = (first_week + timedelta(weeks=offset)).date()
        weekly.append(
            WeeklyPoint(
                week=start.strftime("%b %d"),
                applications=applied_by_week.get(start, 0),
                interviews=interviews_by_week.get(start, 0),
            )
        )

    mode_rows = await session.execute(
        select(Job.work_mode, func.count())
        .join(Application, Application.job_id == Job.id)
        .where(Application.user_id == user.id, Application.stage != Stage.SAVED)
        .group_by(Job.work_mode)
    )
    by_mode = dict(mode_rows.all())

    tracked = select(Application.job_id).where(Application.user_id == user.id)
    jobs = list((await session.scalars(select(Job).where(Job.id.not_in(tracked)))).unique())
    jobs.sort(key=lambda job: (-match_score(user.skills, job), job.id))

    return AnalyticsOut(
        totals=Totals(
            applications=submitted, interviews=interviews, offers=offers, rejected=rejected
        ),
        response_rate=_rate(interviews + rejected, submitted),
        interview_rate=_rate(interviews, submitted),
        offer_rate=_rate(offers, submitted),
        weekly=weekly,
        funnel=[
            FunnelStep(stage="Applied", value=submitted),
            FunnelStep(stage="Responded", value=interviews + rejected),
            FunnelStep(stage="Interview", value=interviews),
            FunnelStep(stage="Offer", value=offers),
        ],
        by_work_mode=[LabelValue(label=mode, value=by_mode.get(mode, 0)) for mode in WORK_MODES],
        top_matches=[
            TopMatch(
                id=job.id,
                title=job.title,
                company=company_out(job),
                match_score=match_score(user.skills, job),
            )
            for job in jobs[:4]
        ],
    )
