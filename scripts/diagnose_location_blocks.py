"""Read-only: eligible AI vacancies blocked only by location/format filters."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Application, CandidateFact, ResumeProfile, RoleProfile, SearchProfile, Vacancy
from app.normalization import contains_term, normalize_text
from app.scoring import matches_search_profile, score_vacancy


KEYWORDS = re.compile(r"\b(ai|ml|machine learning|data scien|data engineer|llm|rag|nlp|genai|generative|inference|mlops)\b", re.I)


def keyword_match(v: Vacancy, s: SearchProfile) -> bool:
    text = normalize_text(f"{v.role_title} {v.description or ''}")
    includes = [normalize_text(x) for x in (s.include_keywords or []) if normalize_text(x)]
    return any(contains_term(text, x) for x in includes)


def main() -> None:
    db = SessionLocal()
    try:
        roles = list(db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
        profiles = list(db.scalars(select(ResumeProfile).where(ResumeProfile.status != "archived")))
        searches = list(db.scalars(select(SearchProfile).where(SearchProfile.enabled.is_(True))))
        facts = list(db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
        app_ids = set(db.scalars(select(Application.vacancy_id)))
        blocked = []
        for v in db.scalars(select(Vacancy).where(Vacancy.status == "open")):
            if not KEYWORDS.search(v.role_title or ""):
                continue
            score = score_vacancy(v, roles, profiles, facts)
            if not score.eligible or v.id in app_ids:
                continue
            full = [s.name for s in searches if matches_search_profile(v, s) and score.score >= s.min_score]
            if full:
                continue
            keyword = [s.name for s in searches if keyword_match(v, s) and score.score >= s.min_score]
            if keyword:
                blocked.append((v, score, keyword))
        print("eligible AI vacancies blocked only by location/format:", len(blocked))
        for v, score, names in blocked:
            print(f"#{v.id} {v.role_title!r} | {getattr(v.company, 'name', '')!r} | score={score.score} | loc={v.location!r} fmt={v.work_format!r} | profiles={names}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
