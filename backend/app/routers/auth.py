from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.config import Settings
from app.deps import (
    CurrentUser,
    RedisDep,
    SessionDep,
    SettingsDep,
    client_ip,
    enforce,
    limit_auth,
)
from app.models import User
from app.schemas import LoginIn, SignupIn, UserOut
from app.security import create_session_token, hash_password, verify_password
from app.seed.loader import create_demo_user
from app.services.serializers import user_out

router = APIRouter(prefix="/api/auth", tags=["auth"])

DUMMY_HASH = hash_password("timing-equaliser")


def set_session_cookie(response: Response, user: User, settings: Settings) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=create_session_token(user.id),
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        path="/",
    )


@router.post(
    "/signup",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_auth)],
)
async def signup(
    payload: SignupIn, response: Response, session: SessionDep, settings: SettingsDep
) -> UserOut:
    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        name=payload.name.strip(),
        skills=[],
        desired_roles=[],
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email exists") from exc
    set_session_cookie(response, user, settings)
    return user_out(user)


@router.post("/login", response_model=UserOut, dependencies=[Depends(limit_auth)])
async def login(
    payload: LoginIn, response: Response, session: SessionDep, settings: SettingsDep
) -> UserOut:
    user = await session.scalar(
        select(User).where(func.lower(User.email) == payload.email.lower(), User.is_demo.is_(False))
    )
    password_ok = verify_password(payload.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not password_ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email or password is incorrect")
    set_session_cookie(response, user, settings)
    return user_out(user)


@router.post("/demo", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def demo(
    request: Request,
    response: Response,
    session: SessionDep,
    redis: RedisDep,
    settings: SettingsDep,
) -> UserOut:
    await enforce(redis, f"demo:{client_ip(request)}", settings.demo_accounts_per_hour, 3600)
    user = await create_demo_user(session, settings.demo_account_ttl_hours)
    set_session_cookie(response, user, settings)
    return user_out(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response, settings: SettingsDep) -> None:
    response.delete_cookie(settings.cookie_name, path="/")


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return user_out(user)
