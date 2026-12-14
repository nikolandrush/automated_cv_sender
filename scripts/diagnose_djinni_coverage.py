"""Read-only diagnostic: why open vacancies have no application."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Application, CandidateFact, ResumeProfile, RoleProfile, SearchProfile, Vacancy
from app.scoring import matches_search_profile, score_vacancy


KEYWORDS = re.compile(r"\b(ai|ml|machine learning|data scien|data engineer|llm|rag|nlp|genai|generative|inference|mlops|python)\b", re.I)


def main() -> None:
    db = SessionLocal()
    try:
        roles = list(db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
        profiles = list(db.scalars(select(ResumeProfile).where(ResumeProfile.status != "archived")))
        searches = list(db.scalars(select(SearchProfile).where(SearchProfile.enabled.is_(True))))
        facts = list(db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
        apps = {a.vacancy_id: a for a in db.scalars(select(Application))}
        vacancies = list(db.scalars(select(Vacancy).where(Vacancy.status == "open").order_by(Vacancy.id.desc())))
        relevant = [v for v in vacancies if KEYWORDS.search(v.role_title or "")]
        print(f"open={len(vacancies)} relevant_titles={len(relevant)}")
        buckets: dict[str, int] = {}
        print("\n=== relevant WITHOUT application ===")
        for v in relevant:
            if v.id in apps:
                continue
            score = score_vacancy(v, roles, profiles, facts)
            matched_search = [s.name for s in searches if matches_search_profile(v, s) and score.score >= s.min_score]
            if score.eligible:
                bucket = "eligible"
            elif not score.matched_profiles:
                bucket = "no_direction"
            elif score.missing_required_terms:
                bucket = "missing_required"
            else:
                bucket = "low_score"
            if not matched_search:
                bucket += "+no_search"
            buckets[bucket] = buckets.get(bucket, 0) + 1
            print(
                f"#{v.id} {v.role_title!r} | {getattr(v.company, 'name', '')!r} | "
                f"score={score.score} eligible={score.eligible} search={matched_search} "
                f"roles={score.matched_profiles} missing={score.missing_required_terms}"
            )
        print("\n=== buckets ===")
        for key, value in sorted(buckets.items(), key=lambda item: -item[1]):
            print(f"{value:4d} {key}")
        print("\n=== relevant WITH application ===")
        for v in relevant:
            app = apps.get(v.id)
            if app is not None:
                print(f"#{v.id} {v.role_title!r} -> app #{app.id} {app.status}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
