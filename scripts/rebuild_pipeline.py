"""Rebuild the vacancy set and push every open vacancy through the full pipeline.

The script is intentionally non-destructive: it re-reads the configured RSS
sources (adding or refreshing postings), then scores every open vacancy,
enriches structured location/work format for eligible Djinni vacancies, runs
semantic CV matching and prepares applications where the evidence supports it.

Usage inside the app image or on the host with the project virtualenv:

    python scripts/rebuild_pipeline.py --submit
"""

from __future__ import annotations

import argparse
import asyncio
import json

from sqlalchemy import func, select

from app.autonomy import AgentOrchestrator
from app.db import SessionLocal
from app.models import Application, Vacancy
from app.djinni_submission import submit_ready_applications


def _counts(db) -> dict[str, int]:
    return {
        "vacancies_open": int(db.scalar(select(func.count()).select_from(Vacancy).where(Vacancy.status == "open")) or 0),
        "applications_total": int(db.scalar(select(func.count()).select_from(Application)) or 0),
        "applications_ready": int(db.scalar(select(func.count()).select_from(Application).where(Application.status == "ready_for_submission")) or 0),
        "applications_submitted": int(db.scalar(select(func.count()).select_from(Application).where(Application.status == "submitted")) or 0),
        "applications_needs_attention": int(db.scalar(select(func.count()).select_from(Application).where(Application.status == "needs_attention")) or 0),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-ingest", action="store_true", help="Skip re-reading source feeds and only run the pipeline over stored vacancies")
    parser.add_argument("--submit", action="store_true", help="Run the authenticated Djinni submit stage for prepared applications")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        report: dict[str, object] = {"before": _counts(db)}
        orchestrator = AgentOrchestrator(db)
        if not args.no_ingest:
            # run_once performs ingestion, a full stored-vacancy rescan and
            # draft re-evaluation under the autonomous lock.
            report["ingestion"] = orchestrator.run_once()
        else:
            report["pipeline"] = orchestrator.process_open_vacancies()
            report["draft_review"] = orchestrator.reevaluate_drafts()
        report["after_pipeline"] = _counts(db)
        if args.submit:
            report["submission"] = asyncio.run(submit_ready_applications(db))
            report["after_submission"] = _counts(db)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
