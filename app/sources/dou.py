from __future__ import annotations

import email.utils
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime

import httpx

from app.sources.base import ParsedPosting


DOU_FEED_URL = "https://jobs.dou.ua/vacancies/feeds/"


def _text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    value = "".join(element.itertext()).strip()
    return value or None


def _published(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
        return parsed.replace(tzinfo=None)
    except (TypeError, ValueError, IndexError):
        return None


def _company_name(item: ET.Element, title: str) -> str:
    company = _text(item.find("company")) or _text(item.find("author"))
    if company:
        return company
    match = re.split(r"\s+(?:в|at|@)\s+", title, maxsplit=1, flags=re.IGNORECASE)
    return match[1].strip() if len(match) == 2 else "Unknown company"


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
            title = _text(item.find("title"))
            url = _text(item.find("link"))
            description = _text(item.find("description"))
            if not title or not url:
                continue
            company = _company_name(item, title)
            external_id = url.rstrip("/").rsplit("/", 1)[-1] or None
            postings.append(ParsedPosting(platform=self.platform, company_name=company, role_title=title, posting_url=url, external_job_id=external_id, application_url=url, raw_title=title, description=description, posted_at=_published(_text(item.find("pubDate")))))
        return postings

    def parse(self, payload: str, source_url: str) -> ParsedPosting:
        postings = self.parse_many(payload, source_url)
        if not postings:
            raise ValueError("DOU RSS feed contains no valid postings")
        return postings[0]

