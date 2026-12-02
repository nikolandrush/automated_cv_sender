from __future__ import annotations

import email.utils
import html
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime

import httpx

from app.sources.base import ParsedPosting


DJINNI_FEED_URL = "https://djinni.co/jobs/rss/"
DJINNI_HOST = "djinni.co"
_TAG_RE = re.compile(r"<[^>]+>")


def _text(element: ET.Element | None) -> str | None:
    if element is None:
        return None
    value = " ".join("".join(element.itertext()).split())
    return value or None


def _description(value: str | None) -> str | None:
    if not value:
        return None
    return " ".join(_TAG_RE.sub(" ", html.unescape(value)).split()) or None


def _published(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return email.utils.parsedate_to_datetime(value).replace(tzinfo=None)
    except (TypeError, ValueError, IndexError):
        return None


def _external_id(url: str) -> str | None:
    match = re.search(r"/jobs/(\d+)(?:-|/|$)", url)
    return match.group(1) if match else url.rstrip("/").rsplit("/", 1)[-1] or None


@dataclass(frozen=True)
class DjinniAdapter:
    platform: str = "djinni"
    feed_url: str = DJINNI_FEED_URL
    timeout_seconds: float = 20.0

    def fetch(self) -> str:
        with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True, headers={"User-Agent": "JobSearchAssistant/0.1"}) as client:
            response = client.get(self.feed_url)
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "unknown")
                raise RuntimeError(f"Djinni rate limited the feed; Retry-After={retry_after}")
            if response.status_code in {401, 403}:
                raise RuntimeError(f"Djinni denied feed access ({response.status_code}); automatic retries are disabled")
            response.raise_for_status()
            return response.text

    def parse_many(self, payload: str, source_url: str | None = None) -> list[ParsedPosting]:
        root = ET.fromstring(payload)
        postings: list[ParsedPosting] = []
        for item in root.findall(".//item"):
            title = _text(item.find("title"))
            url = _text(item.find("link")) or _text(item.find("guid"))
            if not title or not url:
                continue
            description = _description(_text(item.find("description")))
            company = _text(item.find("author")) or _text(item.find("{http://purl.org/dc/elements/1.1/}creator")) or "Unknown company"
            postings.append(
                ParsedPosting(
                    platform=self.platform,
                    company_name=company,
                    role_title=title,
                    posting_url=url,
                    external_job_id=_external_id(url),
                    application_url=url,
                    raw_title=title,
                    description=description,
                    posted_at=_published(_text(item.find("pubDate"))),
                )
            )
        if not postings:
            raise ValueError("Djinni RSS feed contains no valid postings")
        return postings

    def parse(self, payload: str, source_url: str) -> ParsedPosting:
        return self.parse_many(payload, source_url)[0]


class DjinniSubmissionError(RuntimeError):
    """The platform did not provide a verifiable submission result."""


@dataclass(frozen=True)
class DjinniSubmissionResult:
    status: str
    confirmation_url: str
    response_excerpt: str


class DjinniSubmitAdapter:
    """Submit one prepared application through an already authenticated session.

    The caller owns authentication and must explicitly confirm the concrete
    submission. Credentials and cookies are never persisted by this adapter.
    """

    platform = "djinni"

    def __init__(self, timeout_seconds: float = 30.0) -> None:
        self.timeout_seconds = timeout_seconds

    def submit(
        self,
        job_url: str,
        *,
        csrf_token: str,
        answers: dict[str, str],
        message: str,
        email: str,
        name: str | None = None,
        client: httpx.Client,
        user_confirmed: bool = False,
    ) -> DjinniSubmissionResult:
        parsed = httpx.URL(job_url)
        if parsed.scheme != "https" or parsed.host not in {DJINNI_HOST, f"www.{DJINNI_HOST}"}:
            raise DjinniSubmissionError("Submission URL must be an HTTPS Djinni job URL")
        if not user_confirmed:
            raise DjinniSubmissionError("Concrete user confirmation is required before submitting an application")
        if not csrf_token.strip() or not email.strip() or not answers:
            raise DjinniSubmissionError("CSRF token, email, and required recruiter answers are needed")

        data: dict[str, str] = {
            "anon_apply": "false",
            "csrfmiddlewaretoken": csrf_token,
            "message": message,
            "email": email,
            "job_apply": "Надіслати відгук",
        }
        if name:
            data["name"] = name
        data.update(answers)
        response = client.post(job_url, data=data, follow_redirects=True)
        excerpt = " ".join(response.text.split())[:500]
        if response.status_code >= 400:
            raise DjinniSubmissionError(f"Djinni submission failed with HTTP {response.status_code}")
        success_markers = ("відгук надіслано", "application sent", "thank you for applying")
        if not any(marker in response.text.casefold() for marker in success_markers):
            raise DjinniSubmissionError("Djinni response did not contain a verifiable submission confirmation")
        return DjinniSubmissionResult(status="submitted", confirmation_url=str(response.url), response_excerpt=excerpt)
