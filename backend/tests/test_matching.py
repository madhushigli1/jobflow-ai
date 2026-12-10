from types import SimpleNamespace

from app.config import Settings
from app.services.matching import match_score, profile_strength, skill_hits


def job(tags: list[str], requirements: list[str] | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        title="Engineer", tags=tags, description="", requirements=requirements or []
    )


def test_skill_hits_handles_aliases_and_word_boundaries() -> None:
    matched, missing = skill_hits(
        ["Next.js", "Tailwind CSS", "Go"], "We use nextjs and tailwind. Google Cloud."
    )
    assert matched == ["Next.js", "Tailwind CSS"]
    assert missing == ["Go"]


def test_full_overlap_scores_higher_than_none() -> None:
    skills = ["React", "TypeScript"]
    strong = match_score(skills, job(["React", "TypeScript"], ["React and TypeScript"]))
    weak = match_score(skills, job(["Rust", "Kafka"]))
    assert strong == 100
    assert weak == 40


def test_missing_data_returns_neutral_score() -> None:
    assert match_score([], job(["React"])) == 50


def test_profile_strength_reaches_100() -> None:
    assert profile_strength("A", "B", "C", ["x"] * 6, ["r"] * 3) == 100
    assert profile_strength("A", "", "", [], []) == 20


def test_hosted_postgres_urls_are_converted_for_asyncpg() -> None:
    url = "postgresql://u:p@ep-x.neon.tech/db?sslmode=require&channel_binding=require"
    settings = Settings(database_url=url)
    assert settings.database_url == "postgresql+asyncpg://u:p@ep-x.neon.tech/db?ssl=require"
