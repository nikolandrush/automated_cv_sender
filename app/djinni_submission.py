"""Authenticated Djinni submission stage for already prepared applications."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import engine
from app.grey_zone import is_grey_zone_approved, parse_confidence
from app.models import Application, ApplicationStatusHistory, Notification, ResumeProfile, ResumeVersion
from app.normalization import normalize_text
from app.recruiter_answers import append_unresolved_questions_to_bank, resolve_answers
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


_SKIP_FIELD_NAMES = {"message", "cover_letter", "cv_file_upload_id", "flag_msg", "save_msg_template"}


async def _collect_questions(form) -> list[dict[str, object]]:
    """Collect required recruiter questions with field metadata."""
    questions: list[dict[str, object]] = []
    seen: set[str] = set()
    required_fields = form.locator("input[required], textarea[required], select[required]")
    for index in range(await required_fields.count()):
        field = required_fields.nth(index)
        field_type = (await field.get_attribute("type") or "").casefold()
        name = await field.get_attribute("name") or ""
        if not name or field_type == "hidden" or name.casefold() in _SKIP_FIELD_NAMES:
            continue
        key = name.casefold()
        if key in seen:
            continue
        tag = await field.evaluate("(el) => el.tagName.toLowerCase()")
        label = await field.evaluate(
            """(el) => {
                if (el.type === 'radio' || el.type === 'checkbox') {
                    const group = el.closest('fieldset, .form-group, .mb-3, .question, .card');
                    if (group && (group.innerText || '').trim()) return group.innerText.trim();
                }
                const explicit = el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null;
                const own = explicit || el.closest('label');
                const group = el.closest('fieldset, .form-group, .mb-3, .question, .card');
                for (const node of [own, group]) {
                    if (node && (node.innerText || '').trim()) return node.innerText.trim();
                }
                return '';
            }"""
        )
        options: list[str] = []
        if field_type in {"radio", "checkbox"} or tag == "select":
            option_fields = form.locator(f'[name="{name}"]')
            for option_index in range(await option_fields.count()):
                option = option_fields.nth(option_index)
                if tag == "select":
                    options.append(" ".join((await option.inner_text()).split()))
                else:
                    option_label = await option.evaluate(
                        """(el) => {
                            const linked = el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null;
                            const label = linked || el.closest('label');
                            return label ? label.innerText : '';
                        }"""
                    )
                    options.append(" ".join((option_label or "").split()))
        questions.append({
            "name": name,
            "type": field_type,
            "tag": tag,
            "label": " ".join((label or "").split()) or name,
            "options": options,
        })
        seen.add(key)
    return questions


async def _fill_question_answers(form, questions: list[dict[str, object]], answers: dict[str, object]) -> None:
    for question in questions:
        name = str(question["name"])
        answer = answers.get(name)
        if answer is None:
            raise DjinniBrowserError(f"No resolved answer for recruiter question field {name}")
        text = answer.text  # type: ignore[attr-defined]
        field_type = str(question.get("type") or "")
        tag = str(question.get("tag") or "")
        if field_type in {"radio", "checkbox"}:
            option_fields = form.locator(f'input[name="{name}"]')
            chosen = False
            target = normalize_text(text)
            for option_index in range(await option_fields.count()):
                option = option_fields.nth(option_index)
                option_label = await option.evaluate(
                    """(el) => {
                        const linked = el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null;
                        const label = linked || el.closest('label');
                        return label ? label.innerText : '';
                    }"""
                )
                normalized = normalize_text(option_label or "")
                if normalized == target or (target and target in normalized):
                    await option.check()
                    chosen = True
                    break
            if not chosen:
                raise DjinniBrowserError(f"Could not select answer {text!r} for recruiter question field {name}")
        elif tag == "select":
            await form.locator(f'select[name="{name}"]').first.select_option(label=text)
        else:
            field = form.locator(f'[name="{name}"]').first
            if not await field.count():
                raise DjinniBrowserError(f"Recruiter question field {name} disappeared before it could be filled")
            await field.fill(text)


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
        questions = await _collect_questions(form)
        if questions:
            if not settings.djinni_auto_answer_recruiter_questions:
                raise DjinniRecruiterQuestions([str(item["label"]) for item in questions])
            answers, unresolved = resolve_answers(questions)
            if unresolved:
                # Only questions without a verified answer go to the user.
                raise DjinniRecruiterQuestions(unresolved)
            await _fill_question_answers(form, questions, answers)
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


async def _submit_and_record(db: Session, application: Application) -> tuple[str, str]:
    """Attempt one Djinni submission and persist the resulting status.

    Shared by the automatic scheduled pass and the manual "submit now"
    endpoint, so a reviewer clicking the button goes through the exact same
    recording logic (status transitions, recruiter-question notifications) as
    the background loop. Returns (outcome, detail): outcome is one of
    "submitted", "needs_attention", "stopped" (automation itself was
    blocked, e.g. CAPTCHA) or "error"; detail is the human-readable reason,
    the same text that gets written to ApplicationStatusHistory.note, so a
    caller never has to go look at the status history separately to learn
    why a submission didn't go through.
    """
    try:
        outcome = await submit_one(db, application)
        previous = application.status
        application.status = "submitted"
        application.submission_reference = str(outcome["reference"])
        application.submission_confirmed_at = datetime.utcnow()
        application.submitted_at = application.submission_confirmed_at
        detail = f"Djinni submission confirmed: {outcome['reference']}"
        db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status="submitted", note=detail))
        db.commit()
        return "submitted", detail
    except DjinniRecruiterQuestions as exc:
        db.rollback()
        append_unresolved_questions_to_bank(exc.questions, source=f"djinni application #{application.id} ({application.vacancy.role_title})")
        previous = application.status
        questions = "; ".join(exc.questions)
        application.status = "needs_attention"
        detail = f"Djinni recruiter questions require user answers: {questions}. No submission was attempted."
        db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status="needs_attention", note=detail))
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
        return "needs_attention", detail
    except (DjinniNotEligible, DjinniAlreadyApplied, DjinniVacancyInactive) as exc:
        db.rollback()
        previous = application.status
        application.status = "needs_attention"
        detail = f"Djinni submission requires attention: {exc}"
        db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status="needs_attention", note=detail))
        db.commit()
        return "needs_attention", detail
    except (DjinniAutomationBlocked, DjinniAuthenticationRequired) as exc:
        db.rollback()
        detail = f"Djinni submission stopped: {exc}"
        db.add(ApplicationStatusHistory(application_id=application.id, from_status=application.status, to_status=application.status, note=detail))
        db.commit()
        return "stopped", detail
    except DjinniBrowserError as exc:
        db.rollback()
        detail = f"Djinni submission failed: {exc}"
        db.add(ApplicationStatusHistory(application_id=application.id, from_status=application.status, to_status=application.status, note=detail))
        db.commit()
        return "error", detail


async def _submit_ready_locked(db: Session) -> dict[str, int]:
    if not settings.autonomous_auto_submit or not settings.djinni_browser_enabled:
        return {"attempted": 0, "submitted": 0, "blocked": 0}
    result = {"attempted": 0, "submitted": 0, "blocked": 0}
    applications = list(db.scalars(select(Application).where(Application.status == "ready_for_submission", Application.submission_platform == "djinni").order_by(Application.id)))
    for application in applications:
        confidence = parse_confidence(application.notes)
        if (
            confidence is not None
            and confidence <= settings.autonomous_auto_submit_min_confidence
            and not is_grey_zone_approved(application.notes)
        ):
            # Keep low-confidence applications for manual review even if they
            # were prepared earlier under a score-only policy. A reviewed
            # grey-zone application carries an explicit approval marker in its
            # notes and is allowed through.
            result["blocked"] += 1
            continue
        result["attempted"] += 1
        outcome, _detail = await _submit_and_record(db, application)
        if outcome == "submitted":
            result["submitted"] += 1
        elif outcome == "stopped":
            result["blocked"] += 1
            break
        else:
            result["blocked"] += 1
    return result


async def submit_single_application(db: Session, application: Application) -> tuple[str, str]:
    """Submit one specific, already-reviewed Djinni application right now.

    Unlike the scheduled pass, this bypasses the auto-submit confidence
    gate: a reviewer who clicked the button has already decided this one is
    worth sending, regardless of its match confidence. It still requires
    settings.djinni_browser_enabled (the authenticated browser session must
    be configured) and takes the same cross-process lock as the scheduler so
    the two never attempt the same submission twice.
    """
    if not settings.djinni_browser_enabled:
        raise DjinniBrowserError("Djinni browser automation is not enabled")
    lock_conn = engine.connect().execution_options(isolation_level="AUTOCOMMIT")
    try:
        locked = bool(lock_conn.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": SUBMISSION_LOCK_KEY}))
        if not locked:
            raise DjinniBrowserError("Another Djinni submission is in progress; try again shortly")
        try:
            async with djinni_browser_lock():
                return await _submit_and_record(db, application)
        finally:
            lock_conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": SUBMISSION_LOCK_KEY})
    finally:
        lock_conn.close()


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
