import uuid

from fastapi import APIRouter, HTTPException, Response, status
from fastapi.responses import JSONResponse

from app.deps import CurrentUser, SessionDep
from app.schemas import (
    ApplicationCreate,
    ApplicationListOut,
    ApplicationOut,
    ApplicationUpdate,
    Meta,
)
from app.services import applications as service
from app.services.serializers import application_out

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.get("", response_model=ApplicationListOut)
async def list_applications(user: CurrentUser, session: SessionDep) -> ApplicationListOut:
    items = await service.list_for_user(session, user)
    return ApplicationListOut(
        data=[application_out(item, user) for item in items],
        meta=Meta(total=len(items), page=1, page_size=len(items)),
    )


@router.post(
    "",
    response_model=ApplicationOut,
    status_code=status.HTTP_201_CREATED,
    responses={200: {"description": "Already tracked; the existing application is returned"}},
)
async def create_application(
    payload: ApplicationCreate, user: CurrentUser, session: SessionDep, response: Response
) -> ApplicationOut:
    try:
        application, created = await service.create(session, user, payload)
    except service.NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found") from exc
    if not created:
        response.status_code = status.HTTP_200_OK
    return application_out(application, user)


@router.patch(
    "/{application_id}",
    response_model=ApplicationOut,
    responses={409: {"description": "Version conflict; body holds the current application"}},
)
async def update_application(
    application_id: uuid.UUID, payload: ApplicationUpdate, user: CurrentUser, session: SessionDep
) -> ApplicationOut | JSONResponse:
    try:
        application = await service.update_application(session, user, application_id, payload)
    except service.NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found") from exc
    except service.VersionConflict as conflict:
        current = application_out(conflict.current, user)
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "detail": "This application changed since you loaded it",
                "current": current.model_dump(mode="json", by_alias=True),
            },
        )
    return application_out(application, user)


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application(application_id: uuid.UUID, user: CurrentUser, session: SessionDep):
    try:
        await service.delete(session, user, application_id)
    except service.NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found") from exc
