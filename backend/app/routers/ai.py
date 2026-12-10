from collections.abc import AsyncIterator

import orjson
import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal
from app.deps import CurrentUser, SessionDep, limit_ai
from app.models import AiGeneration, Job, User
from app.observability import record_ai_call
from app.schemas import (
    AiResult,
    CoverLetterIn,
    MatchIn,
    MatchResult,
    ResumeAnalysis,
    ResumeAnalysisIn,
)
from app.services.ai.claude import AiService, Usage

router = APIRouter(prefix="/api/ai", tags=["ai"], dependencies=[Depends(limit_ai)])
log = structlog.get_logger()


def get_ai(request: Request) -> AiService:
    return request.app.state.ai


async def save_generation(session: AsyncSession, user: User, feature: str, usage: Usage) -> None:
    record_ai_call(feature, usage)
    session.add(
        AiGeneration(
            user_id=user.id,
            feature=feature,
            model=usage.model,
            used_fallback=usage.source == "fallback",
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            latency_ms=usage.latency_ms,
        )
    )
    await session.commit()


@router.post("/resume-analysis", response_model=AiResult[ResumeAnalysis])
async def resume_analysis(
    payload: ResumeAnalysisIn,
    user: CurrentUser,
    session: SessionDep,
    ai: AiService = Depends(get_ai),
) -> AiResult[ResumeAnalysis]:
    result, usage = await ai.analyze_resume(payload.text, user)
    await save_generation(session, user, "resume_analysis", usage)
    return AiResult[ResumeAnalysis](result=result, source=usage.source)


@router.post("/match", response_model=AiResult[MatchResult])
async def match(
    payload: MatchIn,
    user: CurrentUser,
    session: SessionDep,
    ai: AiService = Depends(get_ai),
) -> AiResult[MatchResult]:
    result, usage = await ai.score_match(payload.job_description, user)
    await save_generation(session, user, "match_score", usage)
    return AiResult[MatchResult](result=result, source=usage.source)


def sse(frame: dict[str, object]) -> bytes:
    return b"data: " + orjson.dumps(frame) + b"\n\n"


@router.post("/cover-letter")
async def cover_letter(
    payload: CoverLetterIn,
    user: CurrentUser,
    session: SessionDep,
    ai: AiService = Depends(get_ai),
) -> StreamingResponse:
    job = await session.get(Job, payload.job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")

    async def frames() -> AsyncIterator[bytes]:
        usage = Usage(source="claude", model=ai.settings.ai_model)
        try:
            async for text in ai.stream_cover_letter(
                job, user, payload.tone, payload.highlight, usage
            ):
                yield sse({"type": "delta", "text": text})
        except Exception as exc:
            log.exception("ai.cover_letter_failed", error=str(exc))
            yield sse({"type": "error", "message": "Generation stopped. Please try again."})
            return
        yield sse({"type": "done", "source": usage.source})
        async with SessionLocal() as write_session:
            await save_generation(write_session, user, "cover_letter", usage)

    return StreamingResponse(
        frames(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
