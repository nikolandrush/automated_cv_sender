"""Authenticated Djinni submission stage for already prepared applications."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Application, ApplicationStatusHistory, ResumeProfile, ResumeVersion
from app.sources.djinni_browser import (
    DjinniAlreadyApplied,
    DjinniAutomationBlocked,
    DjinniBrowserAdapter,
    DjinniBrowserConfig,
    DjinniBrowserError,
    DjinniNotEligible,
    classify_application_page,
)


PROFILE_FILES = {
    "ai-engineer": "CV_AI_Engineer.pdf",
    "agentic-ai-engineer": "CV_Agentic_AI_Engineer.pdf",
    "ml-engineer": "CV_ML_Engineer.pdf",
    "rag-ai-data-engineer": "CV_RAG_AI_Data_Engineer.pdf",
    "ai-platform-inference": "CV_AI_Platform_Inference.pdf",
}


def _resume_version_id(notes: str | None) -> int | None:
    match = re.search(r"resume_version_id=(\d+)", notes or "")
    return int(match.group(1)) if match else None


async def submit_one(db: Session, application: Application) -> dict[str, Any]:
    version_id = _resume_version_id(application.notes)
    version = db.get(ResumeVersion, version_id) if version_id else None
    profile = db.get(ResumeProfile, version.resume_profile_id) if version else None
    if profile is None:
        raise DjinniBrowserError("Prepared application has no resolvable selected CV")
    resume_filename = PROFILE_FILES.get(profile.slug)
    if not resume_filename:
        raise DjinniBrowserError(f"No Djinni-uploaded PDF mapping for CV profile {profile.slug}")
    if not application.submission_url or application.submission_platform != "djinni":
        raise DjinniBrowserError("Application has no supported Djinni submission URL")
    config = DjinniBrowserConfig(
        profile_dir=settings.djinni_browser_profile_dir,
        base_url=settings.djinni_browser_base_url,
        headless=settings.djinni_browser_headless,
        timeout_seconds=settings.djinni_browser_timeout_seconds,
    )
    async with DjinniBrowserAdapter(config) as adapter:
        page = await adapter._page(application.submission_url)

        apply_container = page.locator("#apply_job")
        container_present = await apply_container.count() > 0
        container_empty = container_present and not (await apply_container.inner_text()).strip()
        verdict = classify_application_page(
            await page.locator("body").inner_text(),
            apply_container_present=container_present,
            apply_container_empty=container_empty,
        )
        if verdict == "already_applied":
            raise DjinniAlreadyApplied("Djinni reports that this candidate already applied; no second submission was attempted")
        if verdict == "not_eligible":
            raise DjinniNotEligible(
                "Djinni hides the apply form because the candidate profile does not meet the employer requirements "
                "(for example location or salary expectations); no submission was attempted"
            )

        opener = page.get_by_text("Відгукнутися", exact=False).first
        if await opener.count() and await opener.is_visible():
            await opener.click()
            await page.wait_for_timeout(300)
        form = page.locator("form").first
        message = page.locator(
            "#apply_job textarea[name='message'], #apply_job textarea[name='cover_letter'], "
            "form textarea[name='message'], form textarea[name='cover_letter']"
        ).first
        if not await message.count():
            raise DjinniBrowserError("Djinni application message field was not found; the apply form did not render")
        await message.fill(application.cover_letter or "")
        cv_select = form.locator("select[name='cv_file_upload_id']").first
        if await cv_select.count():
            await cv_select.select_option(label=resume_filename)
        submit = form.locator("button[name='job_apply'], button[type='submit']").first
        if not await submit.count():
            raise DjinniBrowserError("Djinni submit control was not found")
        await submit.click()
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1200)
        if "applied=ok" not in page.url:
            body = (await page.locator("body").inner_text()).casefold()
            if not any(marker in body for marker in ("відгук надіслано", "application sent", "thank you")):
                raise DjinniBrowserError("Djinni did not expose a verifiable submission confirmation")
        return {"status": "submitted", "reference": page.url, "resume_profile_id": profile.id}


async def submit_ready_applications(db: Session) -> dict[str, int]:
    if not settings.autonomous_auto_submit or not settings.djinni_browser_enabled:
        return {"attempted": 0, "submitted": 0, "blocked": 0}
    result = {"attempted": 0, "submitted": 0, "blocked": 0}
    applications = list(db.scalars(select(Application).where(Application.status == "ready_for_submission", Application.submission_platform == "djinni").order_by(Application.id)))
    for application in applications:
        result["attempted"] += 1
        try:
            outcome = await submit_one(db, application)
            previous = application.status
            application.status = "submitted"
            application.submission_reference = str(outcome["reference"])
            application.submission_confirmed_at = datetime.utcnow()
            application.submitted_at = application.submission_confirmed_at
            db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status="submitted", note=f"Djinni automatic submission confirmed: {outcome['reference']}"))
            db.commit()
            result["submitted"] += 1
        except (DjinniNotEligible, DjinniAlreadyApplied) as exc:
            db.rollback()
            previous = application.status
            application.status = "needs_attention"
            db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status="needs_attention", note=f"Djinni automatic submission requires attention: {exc}"))
            db.commit()
            result["blocked"] += 1
            break
        except (DjinniAutomationBlocked, DjinniBrowserError) as exc:
            db.rollback()
            result["blocked"] += 1
            db.add(ApplicationStatusHistory(application_id=application.id, from_status=application.status, to_status=application.status, note=f"Automatic Djinni submission stopped: {exc}"))
            db.commit()
            break
    return result
