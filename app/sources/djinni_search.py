"""Bounded public Djinni search backfill.

The RSS feed only exposes the newest ~100 postings (about three days), so
active vacancies that were posted earlier can never be discovered through the
feed alone. This module walks Djinni's public title search for the enabled
role titles and returns postings that are not yet stored in PostgreSQL.

It is deliberately bounded:

* only public title-search pages are requested,
* one query per enabled role title/alias,
* a small, configurable number of result pages,
* new postings per run are capped,
* every request is rate limited.

It never authenticates, never submits an application, and callers still apply
the normal scoring, evidence and confidence gates before anything is sent.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from urllib.parse import urlencode, urljoin

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RoleProfile, VacancyPosting
from app.normalization import contains_term, normalize_text
from app.sources.base import ParsedPosting
from app.sources.djinni_details import parse_job_details

BASE = "https://djinni.co"
JOB_LINK_RE = re.compile(r'href="(/jobs/(\d+)-[^"#?]+)"')


@dataclass(frozen=True)
class SearchBackfillResult:
    queries: int
    search_pages: int
    urls_found: int
    urls_new: int
    details_fetched: int
    relevant: int
    skipped: int
    postings: list[ParsedPosting]

    def as_summary(self) -> dict[str, int]:
        return {
            "queries": self.queries,
            "search_pages": self.search_pages,
            "urls_found": self.urls_found,
            "urls_new": self.urls_new,
            "details_fetched": self.details_fetched,
            "relevant": self.relevant,
            "skipped": self.skipped,
        }


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=30.0,
        follow_redirects=False,
        headers={"User-Agent": "JobSearchAssistant/0.1"},
    )


def _get(client: httpx.Client, url: str, *, attempts: int = 3) -> httpx.Response | None:
    """GET with retries; ``None`` means the page is permanently unavailable."""
    for attempt in range(1, attempts + 1):
        try:
            response = client.get(url)
        except httpx.HTTPError:
            time.sleep(1.5 * attempt)
            continue
        if response.status_code in {301, 302, 404}:
            return None
        if response.status_code >= 500:
            time.sleep(1.5 * attempt)
            continue
        return response
    return None


def _role_names(roles: list[RoleProfile]) -> list[str]:
    names: list[str] = []
    for role in roles:
        if role.canonical_title:
            names.append(role.canonical_title)
        names.extend(alias for alias in (role.aliases or []) if alias)
    return list(dict.fromkeys(name.strip() for name in names if name and name.strip()))


def _title_matches_roles(title: str, names: list[str]) -> bool:
    normalized = normalize_text(title)
    return any(contains_term(normalized, normalize_text(name)) for name in names)


def _search_urls(client: httpx.Client, query: str, max_pages: int) -> tuple[list[str], int]:
    urls: list[str] = []
    pages = 0
    for page in range(1, max_pages + 1):
        params = {"search_type": "title-only", "all_keywords": query, "page": page}
        response = _get(client, f"{BASE}/jobs/?{urlencode(params)}")
        if response is None:
            break
        pages += 1
        matches = JOB_LINK_RE.findall(response.text)
        if not matches:
            break
        for path, _job_id in matches:
            urls.append(urljoin(BASE, path))
        time.sleep(0.3)
    return list(dict.fromkeys(urls)), pages


def collect_postings(
    db: Session,
    *,
    max_pages: int = 3,
    max_new: int = 40,
) -> SearchBackfillResult:
    """Return relevant postings that are not yet stored.

    Network failures are tolerated: a partial result is still useful and must
    not stop the autonomous cycle.
    """
    roles = list(db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
    queries = _role_names(roles)
    names = queries
    known_ids = set(db.scalars(select(VacancyPosting.external_job_id).where(VacancyPosting.platform == "djinni")))
    seen: set[str] = set()
    postings: list[ParsedPosting] = []
    search_pages = 0
    urls_found = 0
    urls_new = 0
    details_fetched = 0
    skipped = 0

    with _client() as client:
        for query in queries:
            found, pages = _search_urls(client, query, max_pages)
            search_pages += pages
            urls_found += len(found)
            for url in found:
                if url in seen:
                    continue
                seen.add(url)
                match = re.search(r"/jobs/(\d+)", url)
                job_id = match.group(1) if match else None
                if job_id and job_id in known_ids:
                    continue
                urls_new += 1
                if len(postings) >= max_new:
                    continue
                response = _get(client, url)
                if response is None:
                    skipped += 1
                    continue
                details_fetched += 1
                try:
                    details = parse_job_details(response.text)
                except Exception:  # noqa: BLE001 - one malformed page must not stop the backfill
                    skipped += 1
                    continue
                title = details.title or ""
                if not _title_matches_roles(title, names):
                    skipped += 1
                    continue
                postings.append(
                    ParsedPosting(
                        platform="djinni",
                        company_name=details.company_name or "Unknown company",
                        role_title=title,
                        posting_url=url,
                        external_job_id=job_id,
                        application_url=url,
                        raw_title=title,
                        description=details.description,
                        location=details.location,
                        work_format=details.work_format,
                    )
                )
                time.sleep(0.3)

    return SearchBackfillResult(
        queries=len(queries),
        search_pages=search_pages,
        urls_found=urls_found,
        urls_new=urls_new,
        details_fetched=details_fetched,
        relevant=len(postings),
        skipped=skipped,
        postings=postings,
    )
