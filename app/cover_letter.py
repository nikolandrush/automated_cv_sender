"""Short evidence-based cover letters for application preparation."""

from __future__ import annotations

import re

from app.models import CandidateFact, ResumeProfile, Vacancy


def _language(vacancy: Vacancy) -> str:
    text = " ".join(filter(None, [vacancy.role_title, vacancy.description])).casefold()
    cyrillic = len(re.findall(r"[а-яіїєґ]", text))
    latin = len(re.findall(r"[a-z]", text))
    if cyrillic and cyrillic > latin * 0.25:
        return "uk"
    return "en"


def _projects(profile: ResumeProfile, vacancy: Vacancy) -> list[str]:
    vacancy_terms = set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", f"{vacancy.role_title} {vacancy.description or ''}".casefold()))
    headings = re.findall(r"^####\s+(.+)$", profile.markdown_content, flags=re.MULTILINE)
    scored = []
    for index, heading in enumerate(headings):
        terms = set(re.findall(r"[a-z][a-z0-9+#.-]{2,}", heading.casefold()))
        scored.append((len(terms & vacancy_terms), -index, heading))
    scored.sort(reverse=True)
    selected = [item[2] for item in scored[:2]]
    return selected or headings[:2]


def build_cover_letter(vacancy: Vacancy, profile: ResumeProfile, facts: list[CandidateFact] | None = None) -> str:
    language = _language(vacancy)
    text = profile.markdown_content.casefold()
    technologies = [term for term in ("Python", "FastAPI", "PostgreSQL", "LLM", "RAG", "embeddings", "vector search", "LangGraph", "recommendation systems", "forecasting", "local inference") if term.casefold() in text]
    stack = ", ".join(technologies[:4]) or "AI/ML engineering"
    projects = _projects(profile, vacancy)
    if language == "uk":
        examples = "; ".join(projects) if projects else "прикладних AI/ML проєктах"
        return f"Вітаю! Мене зацікавила позиція {vacancy.role_title}. Маю практичний досвід у {stack}. Серед релевантних прикладів — {examples}. Буду радий коротко обговорити, як цей досвід може бути корисним вашій команді.\n\nЗ повагою,\nNikolay Andrushok"
    examples = "; ".join(projects) if projects else "applied AI/ML projects"
    return f"Hello, I am interested in the {vacancy.role_title} role. My background includes practical work with {stack}. Relevant examples include {examples}. I would be glad to discuss how this experience could support your team.\n\nBest regards,\nNikolay Andrushok"
