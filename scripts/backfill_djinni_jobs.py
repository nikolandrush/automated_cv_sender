"""Backfill Djinni vacancies missed by the 100-item RSS window.

The public RSS feed only exposes the newest ~100 postings (about 3 days). This
script walks Djinni's public title search for every enabled RoleProfile and
ingests matching vacancies that are not yet in PostgreSQL.

Usage inside the app image:

    docker compose run --rm --no-deps app python scripts/backfill_djinni_jobs.py
    docker compose run --rm --no-deps app python scripts/backfill_djinni_jobs.py --apply
    docker compose run --rm --no-deps app python scripts/backfill_djinni_jobs.py --apply --url <job-url>

Dry-run by default. It never submits an application; ``--prepare`` only runs the
existing preparation pipeline, which still enforces every scoring and confidence
gate.
"""

from __future__ import annotations

import argparse
import re
import time
from urllib.parse import urljoin, urlencode

import httpx
from sqlalchemy import select

from app.autonomy import AgentOrchestrator
from app.db import SessionLocal
from app.ingestion import PostingIdentityConflict, ingest_posting
from app.models import RoleProfile, VacancyPosting
from app.sources.base import ParsedPosting
from app.sources.djinni_details import parse_job_details

BASE = "https://djinni.co"
JOB_LINK_RE = re.compile(r'href="(/jobs/(\d+)-[^"#?]+)"')
RELEVANT_RE = re.compile(
    r"\b(ai|a\.i\.|ml|machine learning|data scien|data engineer|llm|rag|nlp|genai|"
    r"generative|inference|mlops|computer vision|deep learning|neural)\b",
    re.I,
)
CURATED_QUERIES = [
    "AI Engineer",
    "Middle Senior AI Engineer",
    "ML Engineer",
    "Machine Learning Engineer",
    "Data Scientist",
    "Data Engineer",
    "LLM Engineer",
    "RAG Engineer",
    "GenAI Engineer",
    "MLOps Engineer",
    "NLP Engineer",
    "Computer Vision Engineer",
    "AI Data Engineer",
    "AI Platform Engineer",
]


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=30.0,
        follow_redirects=False,
        headers={"User-Agent": "JobSearchAssistant/0.1"},
    )


def _get(client: httpx.Client, url: str, *, attempts: int = 3) -> httpx.Response | None:
    """GET with retries; returns None when the page is permanently unavailable."""
    for attempt in range(1, attempts + 1):
        try:
            response = client.get(url)
        except httpx.HTTPError as exc:
            print(f"  request error ({attempt}/{attempts}) {url}: {exc}")
            time.sleep(1.5 * attempt)
            continue
        if response.status_code in {301, 302, 404}:
            return None
        if response.status_code >= 500:
            print(f"  server error {response.status_code} ({attempt}/{attempts}) {url}")
            time.sleep(1.5 * attempt)
            continue
        return response
    return None


def search_urls(client: httpx.Client, query: str, max_pages: int) -> dict[str, str]:
    found: dict[str, str] = {}
    for page in range(1, max_pages + 1):
        params = {"search_type": "title-only", "all_keywords": query, "page": page}
        response = _get(client, f"{BASE}/jobs/?{urlencode(params)}")
        if response is None:
            break
        matches = JOB_LINK_RE.findall(response.text)
        if not matches:
            break
        for path, _job_id in matches:
            url = urljoin(BASE, path)
            found.setdefault(url, query)
        time.sleep(0.2)
    return found


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write new postings to PostgreSQL")
    parser.add_argument("--prepare", action="store_true", help="run the existing preparation pipeline after ingesting")
    parser.add_argument("--url", action="append", default=[], help="specific Djinni job URL to backfill")
    parser.add_argument("--max-pages", type=int, default=5)
    parser.add_argument("--limit", type=int, default=0, help="stop after N new postings (0 = no limit)")
    parser.add_argument(
        "--only-explicit",
        action="store_true",
        help="skip the role-title searches and only process --url targets",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        roles = list(db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
        queries = list(dict.fromkeys([*CURATED_QUERIES, *[r.canonical_title for r in roles], *[a for r in roles for a in (r.aliases or [])]]))

        known_ids = set(db.scalars(select(VacancyPosting.external_job_id).where(VacancyPosting.platform == "djinni")))
        candidates: dict[str, str] = {url: "explicit" for url in args.url}

        with _client() as client:
            for query in ([] if args.only_explicit else queries):
                if not query.strip():
                    continue
                found = search_urls(client, query, args.max_pages)
                new = 0
                for url, _ in found.items():
                    job_id = re.search(r"/jobs/(\d+)", url)
                    if job_id and job_id.group(1) in known_ids:
                        continue
                    if url not in candidates:
                        candidates[url] = query
                        new += 1
                print(f"query={query!r} results={len(found)} new_urls={new}")

            print(f"\ncandidate URLs not in DB: {len(candidates)}")
            created = 0
            skipped = 0
            for url, query in candidates.items():
                if args.limit and created >= args.limit:
                    break
                try:
                    response = _get(client, url)
                    if response is None:
                        print(f"skip closed/redirected: {url}")
                        skipped += 1
                        continue
                    details = parse_job_details(response.text)
                except Exception as exc:  # noqa: BLE001 - one bad page must not stop the backfill
                    print(f"skip fetch error {url}: {exc}")
                    skipped += 1
                    continue
                title = details.title or url
                text = f"{title} {details.description or ''}"
                if not RELEVANT_RE.search(text):
                    skipped += 1
                    continue
                job_id = re.search(r"/jobs/(\d+)", url)
                parsed = ParsedPosting(
                    platform="djinni",
                    company_name=details.company_name or "Unknown company",
                    role_title=title,
                    posting_url=url,
                    external_job_id=job_id.group(1) if job_id else None,
                    application_url=url,
                    raw_title=title,
                    description=details.description,
                    location=details.location,
                    work_format=details.work_format,
                )
                print(f"{'INGEST' if args.apply else 'WOULD INGEST'} [{query}] {title!r} / {parsed.company_name!r} / loc={parsed.location!r} fmt={parsed.work_format!r}")
                if args.apply:
                    try:
                        ingest_posting(parsed, db)
                        created += 1
                    except PostingIdentityConflict as exc:
                        print(f"  identity conflict: {exc}")
                        skipped += 1
                time.sleep(0.3)

            print(f"\ncreated={created} skipped={skipped} dry_run={not args.apply}")
            if args.apply and args.prepare and created:
                report = AgentOrchestrator(db).process_open_vacancies()
                print("pipeline:", report)
    finally:
        db.close()


if __name__ == "__main__":
    main()
