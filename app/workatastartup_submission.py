"""Authenticated Work at a Startup submission stage for prepared applications.

Mirrors the Djinni submission stage's safety rules: an apply form question is
only answered when ``app.recruiter_answers`` can map it to a verified fact
(CV content, confirmed candidate facts, or an explicit profile value such as
salary expectation). A question with no verified answer — in particular any
open-ended request for a personal project narrative, a production incident,
or a lifestyle/working-hours commitment — blocks the submission instead of
being guessed, and the application is surfaced to the user exactly like a
Djinni recruiter question.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import engine
from app.grey_zone import is_grey_zone_approved, parse_confidence
from app.models import Application, ApplicationStatusHistory, Notification
from app.recruiter_answers import append_unresolved_questions_to_bank, resolve_answers
from app.sources.workatastartup_browser import (
    WorkAtStartupAlreadyApplied,
    WorkAtStartupApplicationQuestions,
    WorkAtStartupAuthenticationRequired,
    WorkAtStartupBrowserAdapter,
    WorkAtStartupBrowserConfig,
    WorkAtStartupBrowserError,
    workatastartup_browser_lock,
)

SUBMISSION_LOCK_KEY = 73194203


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _build_message(application: Application) -> str:
    if not application.cover_letter:
        raise WorkAtStartupBrowserError("Prepared application has no cover letter to use as the apply message")
    greeting = f"Hi! My name is Mykola Andrushok. {application.cover_letter}"
    return greeting if len(greeting) >= 50 else greeting + " Happy to share more detail on request."


async def submit_one(db: Session, application: Application) -> dict[str, Any]:
    if not application.submission_url or application.submission_platform != "workatastartup":
        raise WorkAtStartupBrowserError("Application has no supported Work at a Startup submission URL")
    message = _build_message(application)
    config = WorkAtStartupBrowserConfig(
        base_url=settings.workatastartup_browser_base_url,
        profile_dir=settings.workatastartup_browser_profile_dir,
        headless=settings.workatastartup_browser_headless,
        timeout_seconds=settings.workatastartup_browser_timeout_seconds,
    )
    async with WorkAtStartupBrowserAdapter(config) as adapter:
        outcome = await adapter.submit_application(application.submission_url, message, resolve_answers=resolve_answers)
        return outcome


async def _submit_ready_locked(db: Session) -> dict[str, int]:
    if not settings.autonomous_auto_submit or not settings.workatastartup_browser_enabled:
        return {"attempted": 0, "submitted": 0, "blocked": 0}
    result = {"attempted": 0, "submitted": 0, "blocked": 0}
    applications = list(
        db.scalars(
            select(Application)
            .where(Application.status == "ready_for_submission", Application.submission_platform == "workatastartup")
            .order_by(Application.id)
        )
    )
    for application in applications:
        confidence = parse_confidence(application.notes)
        if confidence is not None and confidence <= settings.autonomous_auto_submit_min_confidence and not is_grey_zone_approved(application.notes):
            result["blocked"] += 1
            continue
        result["attempted"] += 1
        try:
            outcome = await submit_one(db, application)
            previous = application.status
            application.status = "submitted"
            application.submission_reference = str(outcome["reference"])
            application.submission_confirmed_at = _now()
            application.submitted_at = application.submission_confirmed_at
            db.add(
                ApplicationStatusHistory(
                    application_id=application.id,
                    from_status=previous,
                    to_status="submitted",
                    note=f"Work at a Startup automatic submission confirmed: {outcome['reference']}",
                )
            )
            db.commit()
            result["submitted"] += 1
        except WorkAtStartupApplicationQuestions as exc:
            db.rollback()
            append_unresolved_questions_to_bank(
                exc.questions, source=f"workatastartup application #{application.id} ({application.vacancy.role_title})"
            )
            previous = application.status
            questions = "; ".join(exc.questions)
            application.status = "needs_attention"
            db.add(
                ApplicationStatusHistory(
                    application_id=application.id,
                    from_status=previous,
                    to_status="needs_attention",
                    note=f"Work at a Startup apply form requires user answers: {questions}. No submission was attempted.",
                )
            )
            dedupe_key = f"workatastartup_apply_questions:{application.id}"
            if db.scalar(select(Notification).where(Notification.dedupe_key == dedupe_key)) is None:
                db.add(
                    Notification(
                        kind="workatastartup_apply_questions",
                        dedupe_key=dedupe_key,
                        title=f"Work at a Startup answers required: {application.vacancy.role_title}",
                        body=f"Application #{application.id} needs user answers before it can be submitted. Questions: {questions}. Open {application.submission_url} and answer them manually.",
                        application_id=application.id,
                    )
                )
            db.commit()
            result["blocked"] += 1
            continue
        except WorkAtStartupAlreadyApplied as exc:
            db.rollback()
            previous = application.status
            application.status = "needs_attention"
            db.add(
                ApplicationStatusHistory(
                    application_id=application.id,
                    from_status=previous,
                    to_status="needs_attention",
                    note=f"Work at a Startup automatic submission requires attention: {exc}",
                )
            )
            db.commit()
            result["blocked"] += 1
            continue
        except WorkAtStartupAuthenticationRequired as exc:
            db.rollback()
            result["blocked"] += 1
            db.add(
                ApplicationStatusHistory(
                    application_id=application.id,
                    from_status=application.status,
                    to_status=application.status,
                    note=f"Automatic Work at a Startup submission stopped: {exc}",
                )
            )
            db.commit()
            break
        except WorkAtStartupBrowserError as exc:
            db.rollback()
            result["blocked"] += 1
            db.add(
                ApplicationStatusHistory(
                    application_id=application.id,
                    from_status=application.status,
                    to_status=application.status,
                    note=f"Automatic Work at a Startup submission skipped: {exc}",
                )
            )
            db.commit()
            continue
    return result


async def submit_ready_applications(db: Session) -> dict[str, int]:
    """Submit prepared Work at a Startup applications under a cross-process lock."""
    if not settings.autonomous_auto_submit or not settings.workatastartup_browser_enabled:
        return {"attempted": 0, "submitted": 0, "blocked": 0}
    lock_conn = engine.connect().execution_options(isolation_level="AUTOCOMMIT")
    try:
        locked = bool(lock_conn.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": SUBMISSION_LOCK_KEY}))
        if not locked:
            return {"attempted": 0, "submitted": 0, "blocked": 0, "skipped": 1}
        try:
            async with workatastartup_browser_lock():
                return await _submit_ready_locked(db)
        finally:
            lock_conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": SUBMISSION_LOCK_KEY})
    finally:
        lock_conn.close()
