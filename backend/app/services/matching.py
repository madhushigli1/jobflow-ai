import re
from collections.abc import Iterable

from app.models import Job

ALIASES = {
    "tailwind css": {"tailwind", "tailwind css"},
    "next.js": {"next.js", "nextjs", "next"},
    "typescript": {"typescript", "ts"},
    "javascript": {"javascript", "js"},
    "postgresql": {"postgresql", "postgres"},
    "accessibility": {"accessibility", "a11y", "wcag"},
    "performance": {"performance", "core web vitals", "profiling"},
}


def _terms(skill: str) -> set[str]:
    key = skill.strip().lower()
    return ALIASES.get(key, {key})


def _contains(haystack: str, term: str) -> bool:
    return re.search(rf"(?<![\w.]){re.escape(term)}(?![\w])", haystack) is not None


def skill_hits(skills: Iterable[str], text: str) -> tuple[list[str], list[str]]:
    lowered = text.lower()
    matched: list[str] = []
    missing: list[str] = []
    for skill in skills:
        if any(_contains(lowered, term) for term in _terms(skill)):
            matched.append(skill)
        else:
            missing.append(skill)
    return matched, missing


def job_text(job: Job) -> str:
    return " ".join([job.title, " ".join(job.tags), job.description, *job.requirements])


def match_score(skills: list[str], job: Job) -> int:
    if not skills or not job.tags:
        return 50
    tags_covered, _ = skill_hits(job.tags, " ".join(skills))
    skills_used, _ = skill_hits(skills, job_text(job))
    tag_coverage = len(tags_covered) / len(job.tags)
    skill_coverage = len(skills_used) / len(skills)
    return max(0, min(100, round(40 + 40 * tag_coverage + 20 * skill_coverage)))


def profile_strength(
    name: str, title: str, location: str, skills: list[str], roles: list[str]
) -> int:
    score = 20 if name else 0
    score += 16 if title else 0
    score += 10 if location else 0
    score += min(len(skills), 6) * 7
    score += min(len(roles), 3) * 4
    return min(score, 100)
