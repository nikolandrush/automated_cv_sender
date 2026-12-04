from __future__ import annotations

import email.utils
import html
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

import httpx

from app.sources.base import ParsedPosting


DOU_FEED_URL = "https://jobs.dou.ua/vacancies/feeds/"
_TAG_RE = re.compile(r"<[^>]+>")
_TITLE_SPLIT_RE = re.compile(r"\s+(?:в|у|at|@)\s+", re.IGNORECASE)
_JOB_ID_RE = re.compile(r"/vacancies/(\d+)")
_SALARY_RE = re.compile(r"(?:\$|€|грн|uah|usd|eur|до\s|від\s|от\s)", re.IGNORECASE)


def _text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    value = "".join(element.itertext()).strip()
    return value or None


def _description(value: str | None) -> str | None:
    if not value:
        return None
    text = html.unescape(_TAG_RE.sub(" ", value))
    cleaned = " ".join(text.replace("\xa0", " ").split())
    return cleaned or None


def _published(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
        return parsed.replace(tzinfo=None)
    except (TypeError, ValueError, IndexError):
        return None


def _external_id(url: str) -> str | None:
    match = _JOB_ID_RE.search(url)
    if match:
        return match.group(1)
    path = urlsplit(url).path.rstrip("/")
    return path.rsplit("/", 1)[-1] or None


def _work_format(part: str) -> set[str]:
    folded = part.casefold()
    formats: set[str] = set()
    if "віддален" in folded or "remote" in folded:
        formats.add("remote")
    if "гібрид" in folded or "hybrid" in folded:
        formats.add("hybrid")
    if "офіс" in folded or "office" in folded:
        formats.add("office")
    return formats


def split_dou_title(title: str) -> tuple[str, str, str | None, str | None]:
    """Split DOU's ``Role в Company, salary, location`` title.

    Returns ``(role, company, location, work_format)``. DOU puts salary and
    location into the RSS title, so keeping the raw title as the role would
    break scoring and deduplication.
    """
    parts = _TITLE_SPLIT_RE.split(html.unescape(title), maxsplit=1)
    if len(parts) != 2:
        return title.strip(), "Unknown company", None, None
    role = parts[0].strip()
    tail = [item.strip() for item in parts[1].split(",")]
    company = tail[0] or "Unknown company"
    locations: list[str] = []
    formats: set[str] = set()
    for item in tail[1:]:
        if not item or _SALARY_RE.search(item):
            continue
        formats |= _work_format(item)
        cleaned = re.sub(r"\s*\((?:remote|віддалено)\)", "", item, flags=re.IGNORECASE).strip()
        if cleaned and cleaned.casefold() not in {"віддалено", "remote"} and cleaned not in locations:
            locations.append(cleaned)
    work_format = ", ".join(sorted(formats)) or None
    return role, company, ", ".join(locations) or None, work_format


@dataclass(frozen=True)
class DOUAdapter:
    platform: str = "dou"
    feed_url: str = DOU_FEED_URL
    timeout_seconds: float = 20.0

    def fetch(self) -> str:
        with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True, headers={"User-Agent": "JobSearchAssistant/0.1"}) as client:
            response = client.get(self.feed_url)
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "unknown")
                raise RuntimeError(f"DOU rate limited the feed; Retry-After={retry_after}")
            if response.status_code == 403:
                raise RuntimeError("DOU denied feed access (403); automatic retries are disabled")
            response.raise_for_status()
            return response.text

    def parse_many(self, payload: str, source_url: str | None = None) -> list[ParsedPosting]:
        root = ET.fromstring(payload)
        postings: list[ParsedPosting] = []
        for item in root.findall(".//item"):
            raw_title = _text(item.find("title"))
            url = _text(item.find("link"))
            if not raw_title or not url:
                continue
            role, company, location, work_format = split_dou_title(raw_title)
            postings.append(
                ParsedPosting(
                    platform=self.platform,
                    company_name=company,
                    role_title=role,
                    posting_url=url,
                    external_job_id=_external_id(url),
                    application_url=url,
                    raw_title=raw_title,
                    description=_description(_text(item.find("description"))),
                    location=location,
                    work_format=work_format,
                    posted_at=_published(_text(item.find("pubDate"))),
                )
            )
        return postings

    def parse(self, payload: str, source_url: str) -> ParsedPosting:
        postings = self.parse_many(payload, source_url)
        if not postings:
            raise ValueError("DOU RSS feed contains no valid postings")
        return postings[0]
