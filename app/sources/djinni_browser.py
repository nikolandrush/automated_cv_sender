"""Safe Playwright adapter for an explicitly separate Djinni browser profile.

This module is deliberately independent from the RSS adapter and the matching
engine. It never reads or imports the user's Chrome profile. The first login is
interactive and visible; later runs reuse only the dedicated Playwright profile.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

from app.sources.base import ParsedPosting


class DjinniBrowserError(RuntimeError):
    """Base error for the browser adapter."""


class DjinniAuthenticationRequired(DjinniBrowserError):
    """The dedicated browser profile is not authenticated."""


class DjinniAutomationBlocked(DjinniBrowserError):
    """CAPTCHA, MFA, bot protection, or a changed protected flow was detected."""


class DjinniSubmissionError(DjinniBrowserError):
    """A submission could not be safely completed."""


class DjinniNotEligible(DjinniBrowserError):
    """Djinni hides the apply form because the candidate profile does not match."""


class DjinniAlreadyApplied(DjinniBrowserError):
    """Djinni reports that this candidate already applied to the vacancy."""


class DjinniVacancyInactive(DjinniBrowserError):
    """The vacancy is no longer active and cannot accept applications."""


class DjinniRecruiterQuestions(DjinniBrowserError):
    """The apply form requires answers to recruiter questions.

    The agent must not invent answers. The questions are surfaced to the user
    and the application is kept out of the automatic retry loop.
    """

    def __init__(self, questions: list[str]) -> None:
        self.questions = questions
        super().__init__("Djinni recruiter questions require user answers: " + "; ".join(questions))


ALREADY_APPLIED_MARKERS = (
    "ви вже відгукнулись",
    "вы уже откликнулись",
    "you have already applied",
    "already applied",
)
INELIGIBLE_MARKERS = (
    "не відповідає деяким вимогам",
    "не відповідають вимогам",
    "does not match",
    "doesn't match",
    "not eligible",
)
INACTIVE_MARKERS = (
    "ця вакансія зараз неактивна",
    "вакансія неактивна",
    "this job is no longer active",
    "this vacancy is no longer active",
    "position is closed",
    "vacancy is closed",
)


def is_inactive_vacancy(body_text: str) -> bool:
    text = " ".join(body_text.split()).casefold()
    return any(marker in text for marker in INACTIVE_MARKERS)


def classify_application_page(body_text: str, *, apply_container_present: bool, apply_container_empty: bool) -> str:
    """Classify why the apply form is missing without guessing.

    Returns ``already_applied``, ``not_eligible`` or ``unknown``. A non-empty
    apply container means the form is rendered and must not be classified as a
    block, even when the page also contains generic matching text.
    """
    text = " ".join(body_text.split()).casefold()
    if any(marker in text for marker in ALREADY_APPLIED_MARKERS):
        return "already_applied"
    if apply_container_present and apply_container_empty and any(marker in text for marker in INELIGIBLE_MARKERS):
        return "not_eligible"
    return "unknown"


@dataclass(frozen=True)
class DjinniBrowserConfig:
    base_url: str = "https://djinni.co"
    profile_dir: str = ".runtime/djinni-playwright-profile"
    headless: bool = False
    timeout_seconds: float = 30.0


@dataclass(frozen=True)
class DjinniCandidateProfile:
    name: str | None
    headline: str | None
    email: str | None
    raw_text: str


@dataclass(frozen=True)
class DjinniResume:
    name: str
    url: str | None
    text: str | None = None


@dataclass(frozen=True)
class DjinniApplicationSnapshot:
    job_url: str
    status: str | None
    conversation_url: str | None
    preview: str


def _clean(value: str | None) -> str | None:
    if not value:
        return None
    result = " ".join(value.split())
    return result or None


async def _first_text(page: Any, selector: str) -> str | None:
    locator = page.locator(selector).first
    return _clean(await locator.text_content()) if await locator.count() else None


def _job_id(url: str) -> str | None:
    match = re.search(r"/jobs/(\d+)(?:-|/|$)", url)
    return match.group(1) if match else None


def _canonical_job_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", "")) + "/"


def posting_from_payload(payload: dict[str, Any], base_url: str = "https://djinni.co") -> ParsedPosting:
    """Convert a browser-normalized payload into the existing ingestion contract."""
    url = str(payload.get("url") or payload.get("posting_url") or "") or None
    if url and url.startswith("/"):
        url = urljoin(base_url, url)
    title = _clean(str(payload.get("title") or payload.get("role_title") or ""))
    if not title or not url:
        raise DjinniBrowserError("Djinni job payload must include title and URL")
    return ParsedPosting(
        platform="djinni",
        company_name=_clean(str(payload.get("company") or payload.get("company_name") or "Unknown company")) or "Unknown company",
        role_title=title,
        posting_url=url,
        external_job_id=str(payload.get("id") or _job_id(url) or "") or None,
        application_url=url,
        raw_title=title,
        description=_clean(str(payload.get("description") or "")) or None,
        location=_clean(str(payload.get("location") or "")) or None,
        work_format=_clean(str(payload.get("work_format") or "")) or None,
    )


class DjinniBrowserAdapter:
    platform = "djinni"

    def __init__(self, config: DjinniBrowserConfig | None = None) -> None:
        self.config = config or DjinniBrowserConfig()
        self._playwright: Any = None
        self._context: Any = None

    async def start(self) -> None:
        """Launch Chromium with a dedicated persistent profile."""
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:  # pragma: no cover - depends on local runtime
            raise DjinniBrowserError("Playwright is not installed; install dependencies and browser binaries") from exc
        profile = Path(self.config.profile_dir).expanduser().resolve()
        profile.mkdir(parents=True, exist_ok=True)
        self._playwright = await async_playwright().start()
        self._context = await self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile),
            headless=self.config.headless,
        )
        self._context.set_default_timeout(self.config.timeout_seconds * 1000)

    async def close(self) -> None:
        if self._context is not None:
            await self._context.close()
            self._context = None
        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None

    async def __aenter__(self) -> "DjinniBrowserAdapter":
        await self.start()
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.close()

    def _require_context(self) -> Any:
        if self._context is None:
            raise DjinniBrowserError("Browser adapter is not started")
        return self._context

    async def _page(self, url: str) -> Any:
        context = self._require_context()
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(url, wait_until="domcontentloaded")
        current = page.url.casefold()
        if "/login" in current or "/auth" in current:
            raise DjinniAuthenticationRequired("Authorize Djinni in the visible dedicated Playwright browser first")
        blocked = await page.locator("text=/captcha|verification|two-factor|двухфактор|підтвердження/i").count()
        if blocked:
            raise DjinniAutomationBlocked("Djinni requested CAPTCHA/MFA or additional verification; no bypass was attempted")
        return page

    async def check_authentication(self) -> bool:
        try:
            page = await self._page(f"{self.config.base_url.rstrip('/')}/my/dashboard/")
        except DjinniAuthenticationRequired:
            return False
        return "/my/dashboard" in page.url and "404" not in (await page.title()).casefold()

    async def fetch_profile(self) -> DjinniCandidateProfile:
        page = await self._page(f"{self.config.base_url.rstrip('/')}/my/profile/")
        raw = await page.locator("body").inner_text()
        return DjinniCandidateProfile(
            name=await _first_text(page, "h1"),
            headline=await _first_text(page, "h2"),
            email=_clean(await page.locator("input[type=email]").first.input_value()) if await page.locator("input[type=email]").count() else None,
            raw_text=_clean(raw) or "",
        )

    async def update_profile(
        self,
        *,
        position: str,
        primary_keyword: str,
        experience_description: str,
        highlights: str,
        looking_for: str,
        english_level: str = "B2",
        ukrainian_level: str = "native",
    ) -> dict[str, Any]:
        """Update only the confirmed profile fields through Djinni's own form."""
        page = await self._page(f"{self.config.base_url.rstrip('/')}/my/profile/")
        await page.locator("input[name='position']").fill(position)
        category = page.locator("select[name='primary_keyword_cache']")
        await category.evaluate("(el, value) => { el.value = value; el.dispatchEvent(new Event('change', {bubbles: true})); }", primary_keyword)
        hidden_keyword = page.locator("input[name='_tms_primary_keyword']")
        if await hidden_keyword.count():
            await hidden_keyword.evaluate("(el, value) => { el.value = value; el.dispatchEvent(new Event('change', {bubbles: true})); }", primary_keyword)
        editors = page.locator("[contenteditable=true]")
        if await editors.count() >= 3:
            await editors.nth(0).fill(experience_description)
            await editors.nth(1).fill(highlights)
            await editors.nth(2).fill(looking_for)
        else:
            await page.locator("textarea[name='moreinfo']").fill(experience_description)
            await page.locator("textarea[name='highlights']").fill(highlights)
            await page.locator("textarea[name='looking_for']").fill(looking_for)
        language_levels = page.locator("select[name$='[level]']")
        if await language_levels.count() >= 2:
            await language_levels.nth(0).select_option(english_level)
            await language_levels.nth(1).select_option(ukrainian_level)
        await page.locator("button[type='submit']").click()
        await page.wait_for_load_state("domcontentloaded")
        return {
            "status": "updated",
            "url": page.url,
            "position": await page.locator("input[name='position']").input_value(),
            "primary_keyword": await page.locator("input[name='_tms_primary_keyword']").input_value(),
        }

    async def fetch_resumes(self) -> list[DjinniResume]:
        page = await self._page(f"{self.config.base_url.rstrip('/')}/my/profile/")
        links = page.locator("a[href*='cv'], a[href*='resume'], a[href*='резюме']")
        result: list[DjinniResume] = []
        for index in range(await links.count()):
            link = links.nth(index)
            result.append(DjinniResume(name=_clean(await link.text_content()) or "CV", url=await link.get_attribute("href")))
        return result

    async def fetch_jobs(self, search_url: str | None = None) -> list[ParsedPosting]:
        page = await self._page(search_url or f"{self.config.base_url.rstrip('/')}/my/dashboard/")
        links = page.locator("a[href*='/jobs/']")
        result: list[ParsedPosting] = []
        seen: set[str] = set()
        for index in range(await links.count()):
            link = links.nth(index)
            url = await link.get_attribute("href")
            title = _clean(await link.text_content())
            if not url or not title or url.rstrip("/").endswith("/jobs"):
                continue
            absolute = urljoin(self.config.base_url, url)
            if "show_form=" in absolute or "#apply_job" in absolute or title.casefold() in {"відгукнутися", "apply"}:
                continue
            absolute = _canonical_job_url(absolute)
            if absolute in seen:
                continue
            seen.add(absolute)
            result.append(posting_from_payload({"title": title, "url": absolute}))
        return result

    async def fetch_job(self, job_url: str) -> ParsedPosting:
        page = await self._page(job_url)
        title = await _first_text(page, "h1")
        body = _clean(await page.locator("body").inner_text())
        if not title:
            raise DjinniBrowserError("Djinni job page did not expose a title")
        return posting_from_payload({"title": title, "url": job_url, "description": body})

    async def fetch_application_snapshots(self) -> list[DjinniApplicationSnapshot]:
        page = await self._page(f"{self.config.base_url.rstrip('/')}/my/inbox/")
        links = page.locator("a[href*='application'], a[href*='inbox'], a[href*='dialog']")
        result: list[DjinniApplicationSnapshot] = []
        for index in range(await links.count()):
            link = links.nth(index)
            url = await link.get_attribute("href")
            if not url:
                continue
            result.append(DjinniApplicationSnapshot(job_url=url, status=_clean(await link.text_content()), conversation_url=url, preview=_clean(await link.text_content()) or ""))
        return result

    async def prepare_application_form(self, job_url: str, *, message: str, answers: dict[str, str], resume_path: str | None = None) -> dict[str, Any]:
        """Fill a reviewable form but never click submit."""
        page = await self._page(job_url)
        message_box = page.locator("textarea[name='message'], textarea[name='cover_letter']").first
        if await message_box.count():
            await message_box.fill(message)
        for name, value in answers.items():
            field = page.locator(f"[name='{name}']").first
            if await field.count():
                await field.fill(value)
        if resume_path:
            upload = page.locator("input[type=file]").first
            if await upload.count():
                await upload.set_input_files(resume_path)
        return {"status": "ready_for_user_review", "url": page.url, "submitted": False}

    async def submit_application(self, job_url: str, *, user_confirmed: bool) -> dict[str, Any]:
        if not user_confirmed:
            raise DjinniSubmissionError("Explicit confirmation is required before submitting")
        page = await self._page(job_url)
        submit = page.locator("button[type=submit], input[type=submit]").first
        if not await submit.count():
            raise DjinniSubmissionError("Submission control was not found; application was not sent")
        await submit.click()
        return {"status": "submitted", "url": page.url}
