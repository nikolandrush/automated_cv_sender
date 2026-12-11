"""Repair Djinni postings that were left in ``pending_review``.

Older ingestion treated every item without an employer name as the same company
("Unknown company") and fuzzy-matched unrelated role titles together. A posting
could therefore be suggested against a completely different vacancy and never
become a real vacancy. This script re-reads the public Djinni job page, restores
the real company/title/description and links or creates the correct vacancy.

By default it only prints the planned repairs. Pass ``--apply`` to write them and
``--run-pipeline`` to immediately score the repaired vacancies.

Usage:

    python scripts/repair_pending_postings.py --title-pattern "(ai|ml|llm|data|python)"
    python scripts/repair_pending_postings.py --title-pattern "(ai|ml|llm|data|python)" --apply --run-pipeline
"""

from __future__ import annotations

import argparse
import re

from sqlalchemy import select

from app.autonomy import AgentOrchestrator
from app.db import SessionLocal
from app.models import Company, Vacancy, VacancyPosting
from app.normalization import normalize_text
from app.sources.djinni_details import fetch_job_details

PLACEHOLDER_COMPANIES = {"unknown company", "unknown", "n a", "na"}


def repair_pending_postings(
    db,
    *,
    title_pattern: str | None = None,
    apply: bool = False,
    limit: int | None = None,
) -> dict[str, int]:
    query = (
        select(VacancyPosting)
        .where(VacancyPosting.status == "pending_review", VacancyPosting.platform == "djinni")
        .order_by(VacancyPosting.id)
    )
    postings = list(db.scalars(query))
    pattern = re.compile(title_pattern, re.I) if title_pattern else None
    stats = {
        "candidates": 0,
        "repaired": 0,
        "linked_existing_vacancy": 0,
        "created_vacancy": 0,
        "skipped": 0,
        "errors": 0,
    }
    for posting in postings:
        if limit is not None and stats["repaired"] >= limit:
            break
        if pattern is not None and not pattern.search(posting.raw_title or ""):
            continue
        stats["candidates"] += 1
        try:
            details = fetch_job_details(posting.posting_url or "")
        except Exception as exc:  # noqa: BLE001 - report and continue with other rows
            print(f"skip #{posting.id} {posting.raw_title}: fetch failed: {exc}")
            stats["errors"] += 1
            continue

        company_name = details.company_name or posting.source_company_name
        normalized_company = normalize_text(company_name or "")
        role_title = details.title or posting.raw_title
        if not company_name or normalized_company in PLACEHOLDER_COMPANIES or not role_title:
            print(f"skip #{posting.id} {posting.raw_title}: page has no real company or title")
            stats["skipped"] += 1
            continue

        normalized_role = normalize_text(role_title)
        company = db.scalar(select(Company).where(Company.normalized_name == normalized_company))
        vacancy = None
        if company is not None:
            vacancy = db.scalar(
                select(Vacancy).where(
                    Vacancy.company_id == company.id,
                    Vacancy.normalized_role_title == normalized_role,
                )
            )

        action = "link existing" if vacancy is not None else "create"
        print(
            f"#{posting.id} {posting.raw_title!r} -> {company_name} / {role_title!r} "
            f"(vacancy {vacancy.id if vacancy else 'new'}, {action})"
        )
        if not apply:
            continue

        if company is None:
            company = Company(name=company_name, normalized_name=normalized_company)
            db.add(company)
            db.flush()
        if vacancy is None:
            vacancy = Vacancy(
                company_id=company.id,
                role_title=role_title,
                normalized_role_title=normalized_role,
                description=details.description,
                location=details.location,
                work_format=details.work_format,
                status="open",
            )
            db.add(vacancy)
            db.flush()
            stats["created_vacancy"] += 1
        else:
            stats["linked_existing_vacancy"] += 1
            if not vacancy.description and details.description:
                vacancy.description = details.description
            if not vacancy.location and details.location:
                vacancy.location = details.location
            if not vacancy.work_format and details.work_format:
                vacancy.work_format = details.work_format

        posting.vacancy_id = vacancy.id
        posting.suggested_vacancy_id = None
        posting.status = "confirmed"
        posting.source_company_name = company.name
        posting.source_role_title = role_title
        posting.raw_title = role_title
        posting.similarity_score = None
        db.commit()
        stats["repaired"] += 1
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title-pattern", default=None, help="Only repair titles matching this regex")
    parser.add_argument("--limit", type=int, default=None, help="Maximum number of repaired postings")
    parser.add_argument("--apply", action="store_true", help="Write the repairs (default is dry-run)")
    parser.add_argument("--run-pipeline", action="store_true", help="Score repaired vacancies after applying")
    args = parser.parse_args()

    with SessionLocal() as db:
        stats = repair_pending_postings(
            db,
            title_pattern=args.title_pattern,
            apply=args.apply,
            limit=args.limit,
        )
        print(f"stats: {stats}")
        if args.apply and args.run_pipeline and stats["repaired"]:
            summary = AgentOrchestrator(db).process_open_vacancies()
            print(f"pipeline: {summary}")


if __name__ == "__main__":
    main()
