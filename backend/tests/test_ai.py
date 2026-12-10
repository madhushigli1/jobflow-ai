from collections.abc import AsyncIterator
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import orjson
import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import AiGeneration
from app.schemas import Keywords, MatchResult, ResumeAnalysis

RESUME = (
    "Senior frontend engineer. Led the rebuild of a React and Next.js dashboard, cut load "
    "time 40% and shipped a TypeScript design system used by 6 teams. " * 3
)
JOB_DESCRIPTION = (
    "We need a senior engineer with React, TypeScript and accessibility experience to own "
    "our design system and performance budget."
)
USAGE = SimpleNamespace(input_tokens=321, output_tokens=123)


class FakeStream:
    def __init__(self, chunks: list[str]) -> None:
        self.chunks = chunks

    async def __aenter__(self) -> "FakeStream":
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    @property
    async def text_stream(self) -> AsyncIterator[str]:
        for chunk in self.chunks:
            yield chunk

    async def get_final_message(self) -> SimpleNamespace:
        return SimpleNamespace(stop_reason="end_turn", model="claude-test", usage=USAGE)


class FakeMessages:
    def __init__(self, parsed: Any = None, error: Exception | None = None) -> None:
        self.parsed = parsed
        self.error = error
        self.calls: list[dict[str, Any]] = []

    async def parse(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            stop_reason="end_turn", parsed_output=self.parsed, model="claude-test", usage=USAGE
        )

    def stream(self, **kwargs: Any) -> FakeStream:
        self.calls.append(kwargs)
        return FakeStream(["Dear Stripe team,", "\n\nI build fast UIs."])


@pytest.fixture
def fake_claude(monkeypatch: pytest.MonkeyPatch):
    def install(messages: FakeMessages) -> FakeMessages:
        client = SimpleNamespace(beta=SimpleNamespace(messages=messages))
        monkeypatch.setattr(app.state.ai, "client", client)
        return messages

    return install


async def generations() -> list[AiGeneration]:
    async with SessionLocal() as session:
        return list(await session.scalars(select(AiGeneration)))


def sse_frames(body: str) -> list[dict[str, Any]]:
    return [orjson.loads(line[6:]) for line in body.splitlines() if line.startswith("data: ")]


async def test_ai_requires_sign_in(client: AsyncClient) -> None:
    response = await client.post("/api/ai/resume-analysis", json={"text": RESUME})
    assert response.status_code == 401


async def test_resume_analysis_falls_back_without_key(demo_client: AsyncClient) -> None:
    response = await demo_client.post("/api/ai/resume-analysis", json={"text": RESUME})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "fallback"
    assert 0 <= body["result"]["score"] <= 100
    assert "React" in body["result"]["keywords"]["matched"]
    assert [row.used_fallback for row in await generations()] == [True]


async def test_resume_analysis_uses_claude(demo_client: AsyncClient, fake_claude) -> None:
    analysis = ResumeAnalysis(
        score=88, categories=[], suggestions=[], keywords=Keywords(matched=["React"], missing=[])
    )
    messages = fake_claude(FakeMessages(parsed=analysis))
    body = (await demo_client.post("/api/ai/resume-analysis", json={"text": RESUME})).json()

    assert body == {"result": analysis.model_dump(), "source": "claude"}
    call = messages.calls[0]
    assert call["output_format"] is ResumeAnalysis
    assert call["fallbacks"] == "default"
    assert "<resume>" in call["messages"][0]["content"]
    row = (await generations())[0]
    assert (row.used_fallback, row.input_tokens, row.output_tokens) == (False, 321, 123)


async def test_claude_error_falls_back(demo_client: AsyncClient, fake_claude) -> None:
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    fake_claude(FakeMessages(error=anthropic.APIConnectionError(request=request)))
    body = (
        await demo_client.post("/api/ai/match", json={"jobDescription": JOB_DESCRIPTION})
    ).json()
    assert body["source"] == "fallback"
    MatchResult.model_validate(body["result"])


async def test_match_validates_input(demo_client: AsyncClient) -> None:
    response = await demo_client.post("/api/ai/match", json={"jobDescription": "too short"})
    assert response.status_code == 422


async def test_cover_letter_streams_fallback(demo_client: AsyncClient) -> None:
    response = await demo_client.post(
        "/api/ai/cover-letter", json={"jobId": "fe-stripe-003", "tone": "Bold"}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    frames = sse_frames(response.text)
    assert frames[-1] == {"type": "done", "source": "fallback"}
    letter = "".join(frame["text"] for frame in frames if frame["type"] == "delta")
    assert "Stripe" in letter
    assert "Aria Sharma" in letter


async def test_cover_letter_streams_claude(demo_client: AsyncClient, fake_claude) -> None:
    fake_claude(FakeMessages())
    response = await demo_client.post("/api/ai/cover-letter", json={"jobId": "fe-stripe-003"})
    frames = sse_frames(response.text)
    assert [frame["type"] for frame in frames] == ["delta", "delta", "done"]
    assert frames[-1]["source"] == "claude"
    assert [row.feature for row in await generations()] == ["cover_letter"]


async def test_ai_is_rate_limited(demo_client: AsyncClient) -> None:
    payload = {"jobDescription": JOB_DESCRIPTION}
    statuses = [
        (await demo_client.post("/api/ai/match", json=payload)).status_code for _ in range(21)
    ]
    assert statuses[:20] == [200] * 20
    assert statuses[20] == 429
