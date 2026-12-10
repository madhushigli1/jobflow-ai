import uuid

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Application, ApplicationEvent, EventKind, Job, Stage, User, utcnow
from app.schemas import ApplicationCreate, ApplicationUpdate

STAGE_EVENT_LABELS = {
    Stage.SAVED: "Saved for later",
    Stage.APPLIED: "Applied",
    Stage.INTERVIEW: "Moved to interview",
    Stage.OFFER: "Offer received",
    Stage.REJECTED: "Closed: not selected",
}


class NotFound(Exception):
    pass


class VersionConflict(Exception):
    def __init__(self, current: Application) -> None:
        self.current = current


async def list_for_user(session: AsyncSession, user: User) -> list[Application]:
    stmt = (
        select(Application)
        .where(Application.user_id == user.id)
        .order_by(Application.applied_at.desc())
    )
    return list((await session.scalars(stmt)).unique())


async def get_for_user(
    session: AsyncSession, user: User, application_id: uuid.UUID
) -> Application | None:
    stmt = select(Application).where(
        Application.id == application_id, Application.user_id == user.id
    )
    return (await session.scalars(stmt)).unique().one_or_none()


async def get_for_job(session: AsyncSession, user: User, job_id: str) -> Application | None:
    stmt = select(Application).where(Application.user_id == user.id, Application.job_id == job_id)
    return (await session.scalars(stmt)).unique().one_or_none()


async def create(
    session: AsyncSession, user: User, payload: ApplicationCreate
) -> tuple[Application, bool]:
    if await session.get(Job, payload.job_id) is None:
        raise NotFound
    now = utcnow()
    inserted_id = await session.scalar(
        insert(Application)
        .values(
            id=uuid.uuid4(),
            user_id=user.id,
            job_id=payload.job_id,
            stage=payload.stage,
            applied_at=now,
            version=1,
            updated_at=now,
        )
        .on_conflict_do_nothing(constraint="uq_applications_user_job")
        .returning(Application.id)
    )
    if inserted_id is not None:
        session.add(
            ApplicationEvent(
                application_id=inserted_id,
                kind=EventKind(payload.stage.value),
                label=STAGE_EVENT_LABELS[payload.stage],
                occurred_at=now,
            )
        )
    await session.commit()
    application = await get_for_job(session, user, payload.job_id)
    assert application is not None
    return application, inserted_id is not None


async def update_application(
    session: AsyncSession, user: User, application_id: uuid.UUID, payload: ApplicationUpdate
) -> Application:
    current = await get_for_user(session, user, application_id)
    if current is None:
        raise NotFound
    if current.version != payload.version:
        raise VersionConflict(current)

    changes = payload.model_dump(exclude_unset=True, exclude={"version"})
    stage_changed = "stage" in changes and changes["stage"] != current.stage
    updated_id = await session.scalar(
        update(Application)
        .where(Application.id == application_id, Application.version == payload.version)
        .values(**changes, version=Application.version + 1, updated_at=utcnow())
        .returning(Application.id)
    )
    if updated_id is None:
        await session.rollback()
        fresh = await get_for_user(session, user, application_id)
        if fresh is None:
            raise NotFound
        raise VersionConflict(fresh)

    if stage_changed:
        stage = Stage(changes["stage"])
        session.add(
            ApplicationEvent(
                application_id=application_id,
                kind=EventKind(stage.value),
                label=STAGE_EVENT_LABELS[stage],
            )
        )
    await session.commit()
    session.expunge_all()
    refreshed = await get_for_user(session, user, application_id)
    assert refreshed is not None
    return refreshed


async def delete(session: AsyncSession, user: User, application_id: uuid.UUID) -> None:
    application = await get_for_user(session, user, application_id)
    if application is None:
        raise NotFound
    await session.delete(application)
    await session.commit()
