"""Safe Playwright adapter for a dedicated Work at a Startup browser profile.

This module never reads or imports the user's main Chrome profile. The first
login is interactive and visible; later runs reuse only the dedicated
Playwright profile created for this source.

Work at a Startup (YC's job board) renders everything client-side. Instead of
scraping the rendered DOM for job listings, this adapter drives the real
authenticated page and observes the same first-party network calls the page
itself makes:

* an Algolia search that returns matching ``(job_id, company_id)`` pairs for
  the current filters, paginated by the site's own infinite scroll, and
* ``POST /companies/fetch``, a first-party, session-authenticated endpoint
  that returns full company and job records (including the YC funding-stage
  label) for a set of company ids.

Combining both gives fully structured job data without needing to understand
or replicate Algolia's signed, time-limited search key.
"""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from app.sources.base import ParsedPosting


def workatastartup_browser_lock() -> asyncio.Lock:
    """Return one lock per running event loop.

    The job backfill and the inbox monitor both use the same dedicated
    Chromium profile, so they must never open it concurrently in one process.
    """
    loop = asyncio.get_running_loop()
    lock = getattr(loop, "_workatastartup_browser_lock", None)
    if lock is None:
        lock = asyncio.Lock()
        setattr(loop, "_workatastartup_browser_lock", lock)
    return lock


class WorkAtStartupBrowserError(RuntimeError):
    """Base error for the Work at a Startup browser adapter."""


class WorkAtStartupAuthenticationRequired(WorkAtStartupBrowserError):
    """The dedicated browser profile is not authenticated."""


class WorkAtStartupAlreadyApplied(WorkAtStartupBrowserError):
    """The site reports that this candidate already applied to this job."""


class WorkAtStartupApplicationQuestions(WorkAtStartupBrowserError):
    """The apply form requires answers that are not verified facts.

    The adapter must not invent an engineer's personal narrative (projects,
    production incidents, lifestyle commitments). Unresolved questions are
    surfaced to the user instead, exactly like Djinni's recruiter questions.
    """

    def __init__(self, questions: list[str]) -> None:
        self.questions = questions
        super().__init__("Work at a Startup apply form requires user answers: " + "; ".join(questions))


DEFAULT_COMPANY_STAGES = ("seed", "series_a", "growth", "scale")


@dataclass(frozen=True)
class WorkAtStartupBrowserConfig:
    base_url: str = "https://www.workatastartup.com"
    profile_dir: str = ".runtime/workatastartup-playwright-profile"
    headless: bool = False
    timeout_seconds: float = 30.0
    role: str = "eng"
    role_type: str = "ai"
    us_visa_not_required: bool = True
    # Stages the site itself reports once a company has raised outside money.
    # A company with no stage label at all has disclosed no funding, which is
    # exactly what should be excluded.
    company_stages: tuple[str, ...] = DEFAULT_COMPANY_STAGES
    max_scroll_attempts: int = 20
    scroll_wait_ms: int = 1500


@dataclass(frozen=True)
class WorkAtStartupThreadInfo:
    thread_id: str
    url: str
    company: str | None = None
    preview: str | None = None
    preview_is_own: bool = False


@dataclass(frozen=True)
class WorkAtStartupMessageData:
    message_id: str
    direction: str
    sender: str | None
    body: str
    sent_at_raw: str | None = None


@dataclass
class WorkAtStartupSearchResult:
    postings: list[ParsedPosting] = field(default_factory=list)
    companies_seen: int = 0
    jobs_matched: int = 0
    pages_scanned: int = 0


def _listing_url(config: WorkAtStartupBrowserConfig) -> str:
    params = {
        "role": config.role,
        "role_type": config.role_type,
        "industry": "any",
        "demographic": "any",
        "hasEquity": "any",
        "hasSalary": "any",
        "interviewProcess": "any",
        "tab": "any",
        "layout": "list-compact",
        "sortBy": "created_desc",
    }
    if config.us_visa_not_required:
        params["usVisaNotRequired"] = "true"
    query = urlencode(params)
    if config.company_stages:
        query += "&" + "&".join(f"companyStage={stage}" for stage in config.company_stages)
    return f"{config.base_url.rstrip('/')}/companies?{query}"


def _parse_updated_at(value: str | None) -> datetime | None:
    if not value:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _job_location(job: dict[str, Any], company: dict[str, Any]) -> str | None:
    location = job.get("pretty_location_or_remote") or job.get("location")
    if not location:
        locations = job.get("locations") or []
        location = ", ".join(locations) or None
    location = location or company.get("pretty_location")
    if location and len(location) > 255:
        # Some postings list many near-duplicate per-country locations; the
        # column is VARCHAR(255), so keep only what fits.
        location = location[:254].rstrip() + "…"
    return location


def _job_work_format(job: dict[str, Any]) -> str | None:
    remote = (job.get("remote") or "").casefold()
    if remote == "only":
        return "remote"
    if remote == "yes":
        return "hybrid"
    return None


_REMOTE_COUNTRY_RESTRICTION_RE = re.compile(r"remote\s*\(([^)]*)\)", re.IGNORECASE)
_UNRESTRICTED_REMOTE_WORDS = ("world", "global", "anywhere")


def _is_unrestricted_remote(location: str | None) -> bool:
    """``remote: "only"`` on the job means "no office", not "open to any
    country": the site still lists the eligible countries in the location
    text itself, e.g. "IN / Remote (IN)" for a role that is remote but based
    in India. Only a bare "Remote" (or an explicitly worldwide one) has no
    such restriction.
    """
    if not location:
        return False
    normalized = location.strip().casefold()
    if normalized == "remote":
        return True
    match = _REMOTE_COUNTRY_RESTRICTION_RE.search(normalized)
    if not match:
        # Some other location text entirely (e.g. a city with no "Remote"
        # mention) — not a confirmed unrestricted remote role.
        return False
    inside = match.group(1)
    return any(word in inside for word in _UNRESTRICTED_REMOTE_WORDS)


def build_postings_from_api_payloads(
    *,
    matched_job_ids: set[str],
    companies_by_id: dict[int, dict[str, Any]],
    platform: str = "workatastartup",
) -> WorkAtStartupSearchResult:
    """Combine Algolia hit ids with /companies/fetch payloads into postings.

    ``/companies/fetch`` returns every job a company has posted, so only jobs
    whose id was actually returned by the filtered Algolia search are kept.
    """
    result = WorkAtStartupSearchResult(companies_seen=len(companies_by_id))
    seen_ids: set[str] = set()
    for company in companies_by_id.values():
        stage_label = company.get("waas_stage_label") or "Funding stage not disclosed"
        batch = company.get("batch")
        team_size = company.get("team_size")
        one_liner = company.get("one_liner") or company.get("description") or ""
        header_bits = [f"Stage: {stage_label}"]
        if batch:
            header_bits.append(f"YC batch: {batch}")
        if team_size:
            header_bits.append(f"Team size: {team_size}")
        header = " | ".join(header_bits)
        for job in company.get("jobs") or []:
            job_id = str(job.get("id"))
            if job_id not in matched_job_ids or job_id in seen_ids:
                continue
            # The site's own listing search mixes onsite/hybrid roles in with
            # fully remote ones regardless of URL filters; the candidate only
            # works remote, so anything short of "only" (fully remote) is
            # dropped here rather than left for scoring to catch later.
            if (job.get("remote") or "").casefold() != "only":
                continue
            # "only" just means no office; the listed location can still
            # restrict remote work to specific countries ("IN / Remote
            # (IN)"), which is just as unusable for the candidate as a
            # hybrid role would be.
            if not _is_unrestricted_remote(_job_location(job, company)):
                continue
            seen_ids.add(job_id)
            description_parts = [header, one_liner, job.get("description") or ""]
            result.postings.append(
                ParsedPosting(
                    platform=platform,
                    company_name=company.get("name") or "Unknown company",
                    role_title=job.get("title") or "Unknown role",
                    posting_url=job.get("show_path"),
                    external_job_id=job_id,
                    application_url=job.get("show_path"),
                    raw_title=job.get("title"),
                    description="\n\n".join(part for part in description_parts if part),
                    location=_job_location(job, company),
                    work_format=_job_work_format(job),
                    posted_at=_parse_updated_at(job.get("pretty_updated_at")),
                )
            )
    result.jobs_matched = len(result.postings)
    return result


class WorkAtStartupBrowserAdapter:
    platform = "workatastartup"

    def __init__(self, config: WorkAtStartupBrowserConfig | None = None) -> None:
        self.config = config or WorkAtStartupBrowserConfig()
        self._playwright: Any = None
        self._context: Any = None

    async def start(self) -> None:
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:  # pragma: no cover - depends on local runtime
            raise WorkAtStartupBrowserError("Playwright is not installed; install dependencies and browser binaries") from exc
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

    async def __aenter__(self) -> "WorkAtStartupBrowserAdapter":
        await self.start()
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.close()

    def _require_context(self) -> Any:
        if self._context is None:
            raise WorkAtStartupBrowserError("Browser adapter is not started")
        return self._context

    async def _page(self, url: str) -> Any:
        context = self._require_context()
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(url, wait_until="domcontentloaded")
        if await page.locator("a:has-text('Log in'), button:has-text('Log in')").count():
            raise WorkAtStartupAuthenticationRequired(
                "Authorize Work at a Startup in the visible dedicated Playwright browser first"
            )
        return page

    async def check_authentication(self) -> bool:
        try:
            await self._page(f"{self.config.base_url.rstrip('/')}/conversations")
        except WorkAtStartupAuthenticationRequired:
            return False
        return True

    async def collect_postings(self) -> WorkAtStartupSearchResult:
        """Scrape the current filtered listing using the page's own API calls."""
        context = self._require_context()
        page = context.pages[0] if context.pages else await context.new_page()

        matched_job_ids: set[str] = set()
        companies_by_id: dict[int, dict[str, Any]] = {}
        last_algolia_page = -1
        last_nb_pages = 1
        algolia_seen = 0

        async def on_response(response: Any) -> None:
            nonlocal last_algolia_page, last_nb_pages, algolia_seen
            url = response.url
            try:
                if "algolia" in url and response.request.method == "POST":
                    payload = json.loads(await response.text())
                    for item in payload.get("results", []):
                        for hit in item.get("hits", []):
                            object_id = hit.get("objectID")
                            if object_id is not None:
                                matched_job_ids.add(str(object_id))
                        last_algolia_page = max(last_algolia_page, int(item.get("page", 0)))
                        last_nb_pages = max(last_nb_pages, int(item.get("nbPages", 1)))
                        algolia_seen += 1
                elif "/companies/fetch" in url and response.request.method == "POST":
                    payload = json.loads(await response.text())
                    for company in payload.get("companies", []):
                        company_id = company.get("id")
                        if company_id is not None:
                            companies_by_id[company_id] = company
            except Exception:  # noqa: BLE001 - one malformed response must not break the scrape
                return

        page.on("response", lambda response: asyncio.create_task(on_response(response)))

        listing_url = _listing_url(self.config)
        await page.goto(listing_url, wait_until="networkidle", timeout=int(self.config.timeout_seconds * 1000))
        await page.wait_for_timeout(self.config.scroll_wait_ms)
        if await page.locator("a:has-text('Log in'), button:has-text('Log in')").count():
            raise WorkAtStartupAuthenticationRequired(
                "Authorize Work at a Startup in the visible dedicated Playwright browser first"
            )

        pages_scanned = 0
        for _ in range(self.config.max_scroll_attempts):
            if last_algolia_page >= last_nb_pages - 1 and algolia_seen > 0:
                break
            before = algolia_seen
            await page.mouse.wheel(0, 4000)
            await page.wait_for_timeout(self.config.scroll_wait_ms)
            pages_scanned += 1
            if algolia_seen == before and pages_scanned > 2:
                # No new search page loaded after a couple of extra scrolls:
                # the list is exhausted even if nbPages was never updated.
                break

        result = build_postings_from_api_payloads(
            matched_job_ids=matched_job_ids,
            companies_by_id=companies_by_id,
            platform=self.platform,
        )
        result.pages_scanned = pages_scanned
        return result

    async def submit_application(self, job_url: str, message: str, *, resolve_answers: Any) -> dict[str, Any]:
        """Open a job's Apply modal and submit it if every question is answerable.

        ``resolve_answers`` is ``app.recruiter_answers.resolve_answers`` (passed
        in rather than imported here to avoid a layering dependency from the
        source adapter onto the answer-resolution module). Any question the
        resolver cannot map to a verified fact aborts the submission before
        anything is sent: this method never invents a candidate's personal
        narrative, project history or lifestyle preferences.
        """
        page = await self._page(job_url)
        # The job page is a client-rendered SPA: domcontentloaded fires before
        # React mounts the Apply control.
        await page.wait_for_load_state("networkidle")
        await page.wait_for_timeout(1000)
        apply_button = page.locator("button:has-text('Apply'), a:has-text('Apply')").first
        if not await apply_button.count():
            body = (await page.locator("body").inner_text()).casefold()
            if "applied" in body or "already applied" in body:
                raise WorkAtStartupAlreadyApplied("Work at a Startup reports this job was already applied to")
            raise WorkAtStartupBrowserError("Apply control was not found on the job page")
        await apply_button.click()
        await page.wait_for_timeout(800)

        dialog = page.locator("[role=dialog]").first
        if not await dialog.count():
            raise WorkAtStartupBrowserError("Apply dialog did not open")

        question_blocks = await dialog.evaluate(
            """(el) => {
                const blocks = [];
                el.querySelectorAll('div.mt-3').forEach((block, index) => {
                    const p = block.querySelector('p');
                    if (!p) return;
                    const textarea = block.querySelector('textarea');
                    const radios = Array.from(block.querySelectorAll('input[type=radio]'));
                    if (!textarea && radios.length === 0) return;
                    blocks.push({
                        index,
                        label: p.innerText.replace(/\\s*\\*\\s*$/, '').trim(),
                        type: radios.length ? 'radio' : 'text',
                        options: radios.map(r => (r.closest('label') || {}).innerText || ''),
                        radio_name: radios.length ? radios[0].name : null,
                    });
                });
                return blocks;
            }"""
        )
        items = [
            {
                "name": block.get("radio_name") or f"q_{block['index']}",
                "label": block["label"],
                "type": block["type"],
                "options": [opt.strip() for opt in block.get("options", []) if opt.strip()],
            }
            for block in question_blocks
        ]
        answers, unresolved = resolve_answers(items)
        if unresolved:
            await page.keyboard.press("Escape")
            raise WorkAtStartupApplicationQuestions(unresolved)

        message_field = dialog.locator("#apply-message, textarea").first
        await message_field.fill(message)
        for block in question_blocks:
            name = block.get("radio_name") or f"q_{block['index']}"
            answer = answers.get(name)
            if answer is None:
                continue
            if block["type"] == "radio":
                option = dialog.locator(f"input[type=radio][name='{block['radio_name']}']").locator(
                    "xpath=.."
                ).filter(has_text=answer.text)
                if await option.count():
                    await option.first.click()
            else:
                index = block["index"]
                textarea = dialog.locator("div.mt-3").nth(index).locator("textarea")
                if await textarea.count():
                    await textarea.fill(answer.text)

        send_button = dialog.locator("button:has-text('Send')").first
        if not await send_button.count():
            raise WorkAtStartupBrowserError("Apply dialog Send control was not found")
        await send_button.click()
        await page.wait_for_timeout(1500)
        if await dialog.count():
            body = (await dialog.inner_text()).casefold()
            if "character" in body or "required" in body:
                raise WorkAtStartupBrowserError(f"Work at a Startup rejected the application form: {body[:300]}")
        return {"status": "submitted", "reference": page.url}

    async def fetch_inbox(self) -> list[WorkAtStartupThreadInfo]:
        """Best-effort read of the conversations list.

        Work at a Startup's inbox markup could not be calibrated against a
        real conversation at the time this was written (the account had none
        yet). This extracts every ``/conversations/<id>`` link and its
        visible row text; it should be revisited once real threads exist.
        """
        page = await self._page(f"{self.config.base_url.rstrip('/')}/conversations")
        await page.wait_for_timeout(1000)
        links = await page.locator("a[href^='/conversations/']").evaluate_all(
            "els => els.map(e => ({href: e.getAttribute('href'), text: e.innerText}))"
        )
        threads: list[WorkAtStartupThreadInfo] = []
        seen: set[str] = set()
        for item in links:
            href = item.get("href") or ""
            thread_id = href.rstrip("/").rsplit("/", 1)[-1]
            if not thread_id or thread_id in seen:
                continue
            seen.add(thread_id)
            text = " ".join((item.get("text") or "").split())
            company = text.split(" ")[0] if text else None
            threads.append(
                WorkAtStartupThreadInfo(
                    thread_id=thread_id,
                    url=f"{self.config.base_url.rstrip('/')}{href}",
                    company=company,
                    preview=text or None,
                )
            )
        return threads

    async def fetch_conversation_messages(self, url: str) -> list[WorkAtStartupMessageData]:
        """Best-effort read of one conversation's visible text as a single message.

        Without a real thread to calibrate per-message selectors against,
        this records the whole page's visible text as one message body rather
        than guessing at a bubble structure that might not exist.
        """
        page = await self._page(url)
        await page.wait_for_timeout(1000)
        body = await page.locator("body").inner_text()
        digest = str(abs(hash(body)))
        return [
            WorkAtStartupMessageData(
                message_id=f"{url}:{digest}",
                direction="incoming",
                sender=None,
                body=body,
            )
        ]
