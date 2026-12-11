"""Authenticated Djinni submission stage for already prepared applications."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import engine
from app.grey_zone import parse_confidence
from app.models import Application, ApplicationStatusHistory, Notification, ResumeProfile, ResumeVersion
from app.sources.djinni_browser import (
    INELIGIBLE_MARKERS,
    DjinniAlreadyApplied,
    DjinniAuthenticationRequired,
    DjinniAutomationBlocked,
    DjinniBrowserAdapter,
    DjinniBrowserConfig,
    DjinniBrowserError,
    DjinniNotEligible,
    DjinniRecruiterQuestions,
    DjinniVacancyInactive,
    classify_application_page,
    djinni_browser_lock,
    is_inactive_vacancy,
)


PROFILE_FILES = {
    "ai-engineer": "CV_AI_Engineer.pdf",
    "agentic-ai-engineer": "CV_Agentic_AI_Engineer.pdf",
    "ml-engineer": "CV_ML_Engineer.pdf",
    "rag-ai-data-engineer": "CV_RAG_AI_Data_Engineer.pdf",
    "ai-platform-inference": "CV_AI_Platform_Inference.pdf",
}

# Serializes the submit stage across the scheduler and the manual API run.
# Two concurrent cycles could otherwise select the same ready application and
# attempt to submit it twice.
SUBMISSION_LOCK_KEY = 73194202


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
            await page.wait_for_timeout(500)
        # Never fall back to the first form on the page: Djinni renders a
        # hidden "report a problem" form there, which has unrelated required
        # fields such as flag_msg. Only form#apply_form is the real application.
        form = page.locator("form#apply_form").first
        if not await form.count():
            body_text = await page.locator("body").inner_text()
            if is_inactive_vacancy(body_text):
                raise DjinniVacancyInactive("This Djinni vacancy is no longer active; no submission was attempted")
            lowered = " ".join(body_text.split()).casefold()
            if any(marker in lowered for marker in INELIGIBLE_MARKERS):
                raise DjinniNotEligible(
                    "Djinni hides the apply form because the candidate profile does not meet the employer requirements "
                    "(for example location, language or salary expectations); no submission was attempted"
                )
            raise DjinniBrowserError("Djinni application form did not render; no submission was attempted")
        questions: list[str] = []
        required_fields = form.locator("input[required], textarea[required], select[required]")
        for index in range(await required_fields.count()):
            field = required_fields.nth(index)
            if (await field.get_attribute("type") or "").casefold() == "hidden":
                continue
            name = (await field.get_attribute("name") or "").casefold()
            if name in {"message", "cover_letter", "cv_file_upload_id", "flag_msg"}:
                continue
            label = await field.evaluate(
                """(el) => {
                    const explicit = el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null;
                    const label = explicit || el.closest('label');
                    return label ? label.innerText : null;
                }"""
            )
            name = await field.get_attribute("name")
            question = " ".join((label or name or "unknown question").split())
            if question and question not in questions:
                questions.append(question)
        if questions:
            # Required recruiter questions cannot be answered from confirmed
            # evidence automatically. Never leave them blank and never invent an
            # answer; surface them for user input instead.
            raise DjinniRecruiterQuestions(questions)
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


async def _submit_ready_locked(db: Session) -> dict[str, int]:
    if not settings.autonomous_auto_submit or not settings.djinni_browser_enabled:
        return {"attempted": 0, "submitted": 0, "blocked": 0}
    result = {"attempted": 0, "submitted": 0, "blocked": 0}
    applications = list(db.scalars(select(Application).where(Application.status == "ready_for_submission", Application.submission_platform == "djinni").order_by(Application.id)))
    for application in applications:
        confidence = parse_confidence(application.notes)
        if confidence is not None and confidence <= settings.autonomous_auto_submit_min_confidence:
            # Keep low-confidence applications for manual review even if they
            # were prepared earlier under a score-only policy.
            result["blocked"] += 1
            continue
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
        except DjinniRecruiterQuestions as exc:
            db.rollback()
            previous = application.status
            questions = "; ".join(exc.questions)
            application.status = "needs_attention"
            db.add(ApplicationStatusHistory(
                application_id=application.id,
                from_status=previous,
                to_status="needs_attention",
                note=f"Djinni recruiter questions require user answers: {questions}. No submission was attempted.",
            ))
            dedupe_key = f"djinni_recruiter_questions:{application.id}"
            if db.scalar(select(Notification).where(Notification.dedupe_key == dedupe_key)) is None:
                db.add(Notification(
                    kind="djinni_recruiter_questions",
                    dedupe_key=dedupe_key,
                    title=f"Djinni answers required: {application.vacancy.role_title}",
                    body=f"Application #{application.id} needs user answers before it can be submitted. Questions: {questions}. Open {application.submission_url} and answer them manually.",
                    application_id=application.id,
                ))
            db.commit()
            result["blocked"] += 1
            continue
        except (DjinniNotEligible, DjinniAlreadyApplied, DjinniVacancyInactive) as exc:
            db.rollback()
            previous = application.status
            application.status = "needs_attention"
            db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status="needs_attention", note=f"Djinni automatic submission requires attention: {exc}"))
            db.commit()
            result["blocked"] += 1
            continue
        except (DjinniAutomationBlocked, DjinniAuthenticationRequired) as exc:
            db.rollback()
            result["blocked"] += 1
            db.add(ApplicationStatusHistory(application_id=application.id, from_status=application.status, to_status=application.status, note=f"Automatic Djinni submission stopped: {exc}"))
            db.commit()
            break
        except DjinniBrowserError as exc:
            # A single application-specific DOM/network problem must not block
            # other prepared applications. Keep this one ready for a later
            # retry and continue with the rest.
            db.rollback()
            result["blocked"] += 1
            db.add(ApplicationStatusHistory(application_id=application.id, from_status=application.status, to_status=application.status, note=f"Automatic Djinni submission skipped: {exc}"))
            db.commit()
            continue
    return result


async def submit_ready_applications(db: Session) -> dict[str, int]:
    """Submit prepared Djinni applications under a cross-process lock.

    The scheduler and the manual ``/api/agent/run`` endpoint can both start a
    submit stage. Without serialization they may select the same ready
    application and attempt to send it twice.
    """
    if not settings.autonomous_auto_submit or not settings.djinni_browser_enabled:
        return {"attempted": 0, "submitted": 0, "blocked": 0}
    lock_conn = engine.connect().execution_options(isolation_level="AUTOCOMMIT")
    try:
        locked = bool(lock_conn.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": SUBMISSION_LOCK_KEY}))
        if not locked:
            return {"attempted": 0, "submitted": 0, "blocked": 0, "skipped": 1}
        try:
            async with djinni_browser_lock():
                return await _submit_ready_locked(db)
        finally:
            lock_conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": SUBMISSION_LOCK_KEY})
    finally:
        lock_conn.close()
