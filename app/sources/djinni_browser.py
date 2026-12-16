"""Safe Playwright adapter for an explicitly separate Djinni browser profile.

This module is deliberately independent from the RSS adapter and the matching
engine. It never reads or imports the user's Chrome profile. The first login is
interactive and visible; later runs reuse only the dedicated Playwright profile.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

from app.sources.base import ParsedPosting


# Chromium locks its persistent user-data directory. The submission stage and
# the chat monitor both use the same dedicated Djinni profile, so they must
# never open it concurrently inside this process.
def djinni_browser_lock() -> asyncio.Lock:
    """Return one lock per running event loop.

    Storing the lock on the loop keeps the module safe when test suites call
    the async entry points through several separate ``asyncio.run`` loops.
    """
    loop = asyncio.get_running_loop()
    lock = getattr(loop, "_djinni_browser_lock", None)
    if lock is None:
        lock = asyncio.Lock()
        setattr(loop, "_djinni_browser_lock", lock)
    return lock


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


@dataclass(frozen=True)
class DjinniChatThreadInfo:
    thread_id: str
    url: str
    company: str | None = None
    recruiter: str | None = None
    vacancy_title: str | None = None
    preview: str | None = None
    preview_is_own: bool = False
    date_label: str | None = None


@dataclass(frozen=True)
class DjinniChatMessageData:
    message_id: str
    direction: str
    sender: str | None
    body: str
    sent_at_raw: str | None = None
    sent_at: datetime | None = None


_UK_MONTHS = {
    "січ": 1,
    "лют": 2,
    "бер": 3,
    "кві": 4,
    "тра": 5,
    "чер": 6,
    "лип": 7,
    "сер": 8,
    "вер": 9,
    "жов": 10,
    "лис": 11,
    "гру": 12,
}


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


def parse_djinni_sent_at(raw: str | None) -> datetime | None:
    """Parse Djinni's ``11 гру 2026 11:24`` Ukrainian timestamp.

    Djinni renders timestamps in the account's local (Kyiv) timezone. The
    monitor stores them as naive local time; they are informational only and
    are not used for alert de-duplication.
    """
    if not raw:
        return None
    match = re.search(r"(\d{1,2})\s+([^\s]+)\s+(\d{4})\s+(\d{1,2}):(\d{2})", raw)
    if not match:
        return None
    day, month_token, year, hour, minute = match.groups()
    month = _UK_MONTHS.get(month_token.casefold()[:3])
    if month is None:
        return None
    try:
        return datetime(int(year), month, int(day), int(hour), int(minute))
    except ValueError:
        return None


def _name_tokens(value: str | None) -> set[str]:
    return {token.casefold() for token in re.findall(r"[\w'’]+", value or "") if len(token) > 1}


def parse_djinni_chat_thread(payload: dict[str, Any], base_url: str = "https://djinni.co") -> DjinniChatThreadInfo:
    thread_id = _clean(str(payload.get("thread_id") or ""))
    href = _clean(str(payload.get("url") or ""))
    if not thread_id or not href:
        raise DjinniBrowserError("Djinni chat thread payload must include thread_id and URL")
    url = urljoin(base_url, href)
    if not url.endswith("#last"):
        url = url.rstrip("/") + "/#last"
    return DjinniChatThreadInfo(
        thread_id=thread_id,
        url=url,
        company=_clean(str(payload.get("company") or "")) or None,
        recruiter=_clean(str(payload.get("recruiter") or "")) or None,
        vacancy_title=_clean(str(payload.get("title") or "")) or None,
        preview=_clean(str(payload.get("preview") or "")) or None,
        preview_is_own=bool(payload.get("preview_is_own")),
        date_label=_clean(str(payload.get("date") or "")) or None,
    )


def parse_djinni_chat_message(
    payload: dict[str, Any],
    *,
    candidate_name: str | None = None,
    recruiter: str | None = None,
) -> DjinniChatMessageData:
    raw_id = _clean(str(payload.get("message_id") or ""))
    if not raw_id:
        raise DjinniBrowserError("Djinni chat message payload must include message_id")
    sender = _clean(str(payload.get("sender") or "")) or None
    outgoing = bool(payload.get("outgoing"))
    if not outgoing and sender:
        sender_tokens = _name_tokens(sender)
        candidate_tokens = _name_tokens(candidate_name)
        recruiter_tokens = _name_tokens(recruiter)
        # "Андрушок" is a strict subset of the full candidate name
        # "Андрушок Микола"; a recruiter name is never classified this way.
        if sender_tokens and candidate_tokens and sender_tokens <= candidate_tokens:
            outgoing = True
        elif sender_tokens and recruiter_tokens and sender_tokens <= recruiter_tokens:
            outgoing = False
    body = _clean(str(payload.get("body") or "")) or ""
    sent_at_raw = _clean(str(payload.get("sent_at_raw") or "")) or None
    return DjinniChatMessageData(
        message_id=raw_id,
        direction="outgoing" if outgoing else "incoming",
        sender=sender,
        body=body,
        sent_at_raw=sent_at_raw,
        sent_at=parse_djinni_sent_at(sent_at_raw),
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
        blocked = await page.locator(
            "text=/captcha|recaptcha|hcaptcha|verify you are human|i.?m not a robot"
            "|two-factor authentication|двофакторна автентифікація|двухфакторная аутентификация"
            "|введіть код підтвердження|введите код подтверждения/i"
        ).count()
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

    async def fetch_chat_inbox(self, *, bucket: str = "awaiting") -> tuple[str | None, list[DjinniChatThreadInfo]]:
        """Read the authenticated Djinni inbox without changing any thread state.

        Only real conversations (``div.proposal[data-id]``) are returned;
        suggested-vacancy cards are ignored. No message is ever sent.

        ``bucket`` selects which Djinni inbox tab to read: ``awaiting`` (new
        recruiter messages), ``apply`` (sent applications still waiting on a
        reply), or ``archive``.
        """
        page = await self._page(f"{self.config.base_url.rstrip('/')}/my/inbox/?bucket={bucket}")
        await page.wait_for_timeout(400)
        candidate_name = await _first_text(page, ".user-name")
        payloads = await page.locator("div.proposal[data-id]").evaluate_all(
            """els => els.map(el => {
                const q = selector => el.querySelector(selector);
                const companyLink = q('.company_name a');
                const spans = companyLink ? Array.from(companyLink.querySelectorAll('span')) : [];
                const plain = spans.filter(span => !span.classList.contains('dot'));
                const main = q('.main a.message-text-inner');
                return {
                    thread_id: el.getAttribute('data-id'),
                    url: q('a.proposal-absolute-link')?.getAttribute('href'),
                    company: plain[0]?.innerText?.trim() || null,
                    recruiter: plain[1]?.innerText?.trim() || null,
                    title: q('.job_title a')?.innerText?.trim() || null,
                    preview: main?.innerText?.trim() || null,
                    preview_is_own: !!q('.main .text-gray-600.font-weight-500'),
                    date: q('.date .js-date-value')?.innerText?.trim() || null,
                };
            })"""
        )
        threads = [parse_djinni_chat_thread(payload, self.config.base_url) for payload in payloads]
        return candidate_name, threads

    async def fetch_chat_messages(
        self,
        thread_url: str,
        *,
        candidate_name: str | None = None,
        recruiter: str | None = None,
    ) -> list[DjinniChatMessageData]:
        """Read every rendered message in one conversation."""
        page = await self._page(thread_url)
        await page.wait_for_timeout(300)
        payloads = await page.locator("div.thread-message[id^='msg_']").evaluate_all(
            """els => els.map(el => {
                const q = selector => el.querySelector(selector);
                const nameEl = q('.row .font-weight-500.ms-2');
                const timeEl = q('.row small[data-bs-original-title]');
                const bodyEl = q('.chat .thread-message-body > div');
                return {
                    message_id: (el.id || '').replace(/^msg_/, ''),
                    sender: nameEl?.innerText?.trim() || null,
                    body: bodyEl?.innerText?.trim() || '',
                    sent_at_raw: timeEl?.getAttribute('data-bs-original-title') || null,
                    outgoing: !!q('a.edit-btn'),
                };
            })"""
        )
        return [
            parse_djinni_chat_message(payload, candidate_name=candidate_name, recruiter=recruiter)
            for payload in payloads
        ]

    async def send_chat_message(self, thread_url: str, message: str) -> dict[str, Any]:
        """Send a plain follow-up message in an existing Djinni conversation.

        There is no attachment field in this form; Djinni only lets the CV
        shared with a thread be changed separately, via ``update_attached_cv``.
        """
        page = await self._page(thread_url)
        box = page.locator("form.js-inbox-reply-form textarea[name='message']").first
        if not await box.count():
            raise DjinniBrowserError("Reply box was not found on the thread page")
        await box.fill(message)
        submit = page.locator("form.js-inbox-reply-form button[type=submit]").first
        if not await submit.count():
            raise DjinniBrowserError("Reply submit control was not found")
        await submit.click()
        await page.wait_for_timeout(800)
        return {"status": "sent", "url": thread_url}

    async def read_attached_cv(self, thread_url: str) -> str | None:
        """Return the CV filename currently shared with this application thread.

        The visible label is CSS-truncated, so the real filename is taken
        from the download link's URL path instead.
        """
        page = await self._page(thread_url)
        link = page.locator("#cv_shared_block a[href*='.pdf']").first
        if not await link.count():
            return None
        href = await link.get_attribute("href")
        if not href:
            return None
        return unquote(urlsplit(href).path.rsplit("/", 1)[-1]) or None

    async def update_attached_cv(self, thread_url: str, cv_filename: str) -> dict[str, Any]:
        """Switch the CV shared with this thread to one already uploaded to Djinni.

        Matches ``cv_filename`` against the ``data-cv-name`` of each option in
        the site's own CV picker; nothing is changed if no exact match exists.
        """
        page = await self._page(thread_url)
        toggle = page.locator("#cv_shared_block [data-bs-toggle='dropdown']").first
        if not await toggle.count():
            raise DjinniBrowserError("CV menu toggle was not found on the thread page")
        await toggle.click()
        change_link = page.get_by_text("Змінити резюме").first
        if not await change_link.count():
            raise DjinniBrowserError("'Change CV' option was not found")
        await change_link.click()
        await page.wait_for_timeout(500)
        select = page.locator("select[name='cv_file_upload_id']").first
        if not await select.count():
            raise DjinniBrowserError("CV picker did not open")
        option_value = await select.evaluate(
            "(el, wanted) => { const opt = Array.from(el.options).find(o => o.dataset.cvName === wanted); return opt ? opt.value : null; }",
            cv_filename,
        )
        if option_value is None:
            return {"status": "not_found", "cv_filename": cv_filename}
        current_value = await select.evaluate("el => el.value")
        if current_value == option_value:
            return {"status": "unchanged", "cv_filename": cv_filename}
        await select.select_option(value=option_value)
        submit = page.locator("#cv_form button[name='share_cv']").first
        if not await submit.count():
            raise DjinniBrowserError("CV update submit control was not found")
        await submit.click()
        await page.wait_for_timeout(800)
        return {"status": "updated", "cv_filename": cv_filename}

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
