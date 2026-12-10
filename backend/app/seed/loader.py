import secrets
import uuid
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Any

import orjson
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Application, ApplicationEvent, Company, EventKind, Job, User, utcnow
from app.security import hash_password

SEED_FILE = Path(__file__).with_name("seed_data.json")
DEMO_EMAIL_DOMAIN = "demo.jobflow.app"


@cache
def seed_data() -> dict[str, Any]:
    return orjson.loads(SEED_FILE.read_bytes())


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _shift_to_now(latest: datetime) -> timedelta:
    return utcnow() - timedelta(days=1) - latest


def _company_id(name: str) -> str:
    return name.lower().replace(" ", "-")


def event_kind(label: str) -> EventKind:
    text = label.lower()
    rules = [
        ("saved", EventKind.SAVED),
        ("applied", EventKind.APPLIED),
        ("screen", EventKind.SCREEN),
        ("interview", EventKind.INTERVIEW),
        ("onsite", EventKind.INTERVIEW),
        ("offer", EventKind.OFFER),
        ("reject", EventKind.REJECTED),
    ]
    return next((kind for needle, kind in rules if needle in text), EventKind.NOTE)


async def load_catalog(session: AsyncSession) -> int:
    jobs = seed_data()["jobs"]
    shift = _shift_to_now(max(_parse(job["postedAt"]) for job in jobs))
    companies = {_company_id(job["company"]["name"]): job["company"] for job in jobs}

    company_rows = [{"id": cid, **company} for cid, company in companies.items()]
    stmt = insert(Company).values(company_rows)
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[Company.id],
            set_={col: stmt.excluded[col] for col in ("name", "logo", "brand", "size", "industry")},
        )
    )

    job_rows = [
        {
            "id": job["id"],
            "company_id": _company_id(job["company"]["name"]),
            "title": job["title"],
            "location": job["location"],
            "work_mode": job["workMode"],
            "employment_type": job["type"],
            "level": job["level"],
            "salary_min": job["salaryMin"],
            "salary_max": job["salaryMax"],
            "tags": job["tags"],
            "description": job["description"],
            "responsibilities": job["responsibilities"],
            "requirements": job["requirements"],
            "perks": job["perks"],
            "posted_at": _parse(job["postedAt"]) + shift,
            "applicants": job["applicants"],
            "featured": job.get("featured", False),
        }
        for job in jobs
    ]
    stmt = insert(Job).values(job_rows)
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[Job.id],
            set_={col: stmt.excluded[col] for col in job_rows[0] if col != "id"},
        )
    )
    await session.commit()
    return len(job_rows)


async def delete_expired_demo_users(session: AsyncSession, ttl_hours: int) -> None:
    cutoff = utcnow() - timedelta(hours=ttl_hours)
    await session.execute(delete(User).where(User.is_demo, User.created_at < cutoff))


async def create_demo_user(session: AsyncSession, ttl_hours: int) -> User:
    await delete_expired_demo_users(session, ttl_hours)
    data = seed_data()
    profile = data["user"]
    user = User(
        id=uuid.uuid4(),
        email=f"demo-{secrets.token_hex(6)}@{DEMO_EMAIL_DOMAIN}",
        password_hash=hash_password(secrets.token_urlsafe(32)),
        name=profile["name"],
        title=profile["title"],
        location=profile["location"],
        skills=profile["skills"],
        desired_roles=profile["desiredRoles"],
        is_demo=True,
    )
    session.add(user)
    await session.flush()

    applications = data["applications"]
    latest = max(_parse(e["date"]) for app in applications for e in app["timeline"])
    shift = _shift_to_now(latest)
    for seeded in applications:
        application = Application(
            id=uuid.uuid4(),
            user_id=user.id,
            job_id=seeded["job"]["id"],
            stage=seeded["stage"],
            applied_at=_parse(seeded["appliedAt"]) + shift,
            next_step=seeded.get("nextStep"),
            notes=seeded.get("notes"),
            version=1,
        )
        application.events = [
            ApplicationEvent(
                kind=event_kind(event["label"]),
                label=event["label"],
                occurred_at=_parse(event["date"]) + shift,
            )
            for event in seeded["timeline"]
        ]
        session.add(application)
    await session.commit()
    return user
