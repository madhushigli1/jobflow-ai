import re

from app.models import Job, User
from app.schemas import (
    CategoryScore,
    Keywords,
    MatchResult,
    ResumeAnalysis,
    Suggestion,
    Tone,
)
from app.services.matching import skill_hits

STRONG_VERBS = ("led", "built", "shipped", "designed", "improved", "owned", "scaled", "drove")
METRIC = re.compile(r"\d+%|\$\d+|\d+x")


def _clamp(value: float) -> int:
    return max(0, min(100, round(value)))


def analyze_resume(text: str, user: User) -> ResumeAnalysis:
    words = text.split()
    lowered = text.lower()
    verb_hits = sum(1 for verb in STRONG_VERBS if re.search(rf"\b{verb}\b", lowered))
    metric_count = len(METRIC.findall(text))

    impact = _clamp(40 + metric_count * 12 + (10 if metric_count else 0))
    clarity = _clamp(50 + min(len(words), 200) / 8)
    action = _clamp(45 + verb_hits * 9)
    matched, missing = skill_hits(user.skills, text)
    keyword = _clamp(len(matched) / len(user.skills) * 100) if user.skills else 50

    suggestions: list[Suggestion] = []
    if not metric_count:
        suggestions.append(
            Suggestion(
                severity="high", text="Quantify your impact, for example 'cut load time 40%'."
            )
        )
    if verb_hits < 3:
        suggestions.append(
            Suggestion(
                severity="medium", text="Start bullets with strong verbs: led, shipped, built."
            )
        )
    if missing:
        suggestions.append(
            Suggestion(
                severity="medium", text=f"Surface missing keywords: {', '.join(missing[:3])}."
            )
        )
    if len(words) < 120:
        suggestions.append(Suggestion(severity="low", text="Add more detail; this reads short."))
    if len(words) > 600:
        suggestions.append(Suggestion(severity="low", text="Tighten it to one page of signal."))
    if not suggestions:
        suggestions.append(
            Suggestion(severity="low", text="Strong resume. Tailor keywords per role.")
        )

    return ResumeAnalysis(
        score=round((impact + clarity + action + keyword) / 4),
        categories=[
            CategoryScore(label="Impact & metrics", score=impact),
            CategoryScore(label="Clarity", score=clarity),
            CategoryScore(label="Action verbs", score=action),
            CategoryScore(label="Keyword match", score=keyword),
        ],
        suggestions=suggestions,
        keywords=Keywords(matched=matched, missing=missing),
    )


def score_match(job_description: str, user: User) -> MatchResult:
    matched, missing = skill_hits(user.skills, job_description)
    base = len(matched) / len(user.skills) * 100 if user.skills else 50
    score = _clamp(base * 0.85 + 15)
    if score >= 85:
        summary = "Excellent fit. Apply with confidence and lead with your matching strengths."
    elif score >= 70:
        summary = "Solid fit. Tailor your resume to highlight the matched skills."
    else:
        summary = "Stretch role. Emphasise transferable experience and close the gaps over time."
    return MatchResult(score=score, matched=matched, missing=missing, summary=summary)


def cover_letter(job: Job, user: User, tone: Tone, highlight: str) -> str:
    company = job.company.name
    skills = ", ".join(user.skills[:4])
    openers = {
        "Professional": f"Dear {company} Hiring Team,\n\nI am writing to express my strong "
        f"interest in the {job.title} role at {company}.",
        "Friendly": f"Hi {company} team,\n\nThe {job.title} opening caught my eye straight away.",
        "Bold": f"{company} team,\n\nYou are looking for a {job.title}. Here is why that is me.",
    }
    closers = {
        "Professional": f"I would welcome the chance to discuss how I can contribute to {company}."
        f" Thank you for your consideration.\n\nSincerely,\n{user.name}",
        "Friendly": f"I would love to chat about how I can help {company} ship something great."
        f" Thanks for reading!\n\nWarmly,\n{user.name}",
        "Bold": f"Let's build something exceptional together.\n\n{user.name}",
    }
    detail = (
        f" In particular, {highlight.strip()}"
        if highlight.strip()
        else f" I have spent the last few years building fast, polished products with {skills}."
    )
    return "\n\n".join(
        [
            openers[tone],
            f"As a {user.title} based in {user.location}, I do my best work where craft meets "
            f"performance.{detail} My toolkit, {skills}, maps directly to what this role needs.",
            f"What draws me to {company} is the bar you set for quality. I care about the details "
            f"that make products feel effortless, and I would bring that to the {job.title} team.",
            closers[tone],
        ]
    )
