"""Grey-zone confidence backfill and catch-up reporting.

Application confidence used to be stored only when an application was created.
Older applications therefore had no ``match_confidence`` value, which made both
the hourly grey-zone counter and the Telegram digest blind to them. This module
backfills confidence from the already persisted semantic-match rows and builds
one consolidated catch-up digest for historical grey-zone applications.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Application, Notification, SemanticMatch, Vacancy, VacancyPosting
from app.telegram import send_telegram_message, telegram_configured

CONFIDENCE_RE = re.compile(r"(?:^|[^A-Za-z0-9_])match_confidence=([0-9.]+)")
GREY_ZONE_APPROVAL_RE = re.compile(r"(?:^|[^A-Za-z0-9_])grey_zone_approved=(true|1)", re.IGNORECASE)
DIGEST_DEDUPE_KEY = "grey_zone_backfill_digest"
ACTIVE_STATUSES = ("draft", "ready_for_submission", "needs_attention")
MAX_DIGEST_ENTRIES = 25


@dataclass(frozen=True)
class GreyZoneEntry:
    application_id: int
    status: str
    title: str
    company: str | None
    confidence: float
    score: int | None
    url: str | None


def parse_confidence(notes: str | None) -> float | None:
    match = CONFIDENCE_RE.search(notes or "")
    return float(match.group(1)) if match else None


def is_grey_zone_approved(notes: str | None) -> bool:
    """Return whether the user explicitly approved a low-confidence submission."""
    return GREY_ZONE_APPROVAL_RE.search(notes or "") is not None


def _parse_score(notes: str | None) -> int | None:
    match = re.search(r"(?:^|[^A-Za-z0-9_])score=(\d+)", notes or "")
    return int(match.group(1)) if match else None


def semantic_confidences(db: Session, vacancy_ids: list[int]) -> dict[int, float]:
    """Return the best eligible confidence per vacancy from persisted matches."""
    if not vacancy_ids:
        return {}
    rows = db.execute(
        select(SemanticMatch.vacancy_id, SemanticMatch.status, SemanticMatch.score)
        .where(SemanticMatch.vacancy_id.in_(vacancy_ids))
    ).all()
    eligible: dict[int, float] = {}
    any_score: dict[int, float] = {}
    for vacancy_id, status, score in rows:
        any_score[vacancy_id] = max(any_score.get(vacancy_id, 0.0), float(score))
        if status == "ELIGIBLE":
            eligible[vacancy_id] = max(eligible.get(vacancy_id, 0.0), float(score))
    # Mirror the live matcher: prefer an eligible CV, otherwise use the best
    # score so the value is never invented when every CV is blocked.
    return {vacancy_id: eligible.get(vacancy_id, any_score[vacancy_id]) for vacancy_id in any_score}


def backfill_application_confidence(db: Session) -> dict[str, int]:
    """Persist missing ``match_confidence`` values for all existing applications."""
    missing = [
        application
        for application in db.scalars(select(Application).order_by(Application.id))
        if parse_confidence(application.notes) is None
    ]
    if not missing:
        return {"applications_checked": 0, "confidence_backfilled": 0, "confidence_unavailable": 0}
    confidences = semantic_confidences(db, sorted({application.vacancy_id for application in missing}))
    updated = 0
    unavailable = 0
    for application in missing:
        confidence = confidences.get(application.vacancy_id)
        if confidence is None:
            unavailable += 1
            continue
        existing = application.notes or ""
        application.notes = f"{existing}; match_confidence={confidence:.3f}".lstrip("; ")
        updated += 1
    db.commit()
    return {
        "applications_checked": len(missing),
        "confidence_backfilled": updated,
        "confidence_unavailable": unavailable,
    }


def active_grey_zone_entries(
    db: Session,
    *,
    grey_zone_min: float | None = None,
    grey_zone_max: float | None = None,
) -> list[GreyZoneEntry]:
    """Collect current non-submitted applications whose confidence is grey."""
    minimum = settings.telegram_grey_zone_min if grey_zone_min is None else grey_zone_min
    maximum = settings.telegram_grey_zone_max if grey_zone_max is None else grey_zone_max
    applications = list(
        db.scalars(
            select(Application)
            .where(Application.status.in_(ACTIVE_STATUSES))
            .order_by(Application.id)
        )
    )
    entries: list[GreyZoneEntry] = []
    for application in applications:
        confidence = parse_confidence(application.notes)
        if confidence is None or not (minimum <= confidence <= maximum):
            continue
        vacancy = db.get(Vacancy, application.vacancy_id)
        if vacancy is None:
            continue
        posting = db.get(VacancyPosting, application.posting_id) if application.posting_id else None
        url = application.submission_url
        if not url and posting is not None:
            url = posting.application_url or posting.posting_url
        company = getattr(getattr(vacancy, "company", None), "name", None)
        if (not company or company.casefold() == "unknown company") and posting is not None:
            company = posting.source_company_name
        entries.append(
            GreyZoneEntry(
                application_id=application.id,
                status=application.status,
                title=vacancy.role_title,
                company=company,
                confidence=confidence,
                score=_parse_score(application.notes),
                url=url,
            )
        )
    return entries


def build_grey_zone_digest(entries: list[GreyZoneEntry], *, total: int | None = None) -> str:
    total = len(entries) if total is None else total
    lines = [
        "🟡 Сводка по серой зоне 0.50–0.79",
        f"Активных вакансий с уверенностью 0.50–0.79: {total}",
        "",
    ]
    for entry in entries[:MAX_DIGEST_ENTRIES]:
        heading = f"#{entry.application_id} · {entry.title}"
        if entry.company:
            heading += f" · {entry.company}"
        lines.append(heading)
        details = f"   confidence {entry.confidence * 100:.1f}% · статус {entry.status}"
        if entry.score is not None:
            details += f" · score {entry.score}"
        lines.append(details)
        if entry.url:
            lines.append(f"   {entry.url}")
        lines.append("")
    if total > len(entries[:MAX_DIGEST_ENTRIES]):
        lines.append(f"… и ещё {total - len(entries[:MAX_DIGEST_ENTRIES])} вакансий.")
    return "\n".join(lines).strip()


def send_grey_zone_backfill_digest(db: Session) -> bool:
    """Send one catch-up digest for historical grey-zone applications.

    New applications keep their immediate per-vacancy alert. This digest only
    exists to surface applications created before confidence backfilling was
    introduced; the Notification row makes it a true one-time message.
    """
    existing = db.scalar(select(Notification).where(Notification.dedupe_key == DIGEST_DEDUPE_KEY))
    if existing is not None:
        return False
    if not telegram_configured():
        return False

    entries = active_grey_zone_entries(db)
    if not entries:
        return False

    # Applications created after the immediate grey-zone alert existed already
    # produced their own notification; do not repeat them in the catch-up.
    alerted_titles = set(
        db.scalars(select(Notification.title).where(Notification.kind == "grey_zone_vacancy"))
    )
    entries = [entry for entry in entries if f"Grey zone vacancy: {entry.title}" not in alerted_titles]
    if not entries:
        db.add(
            Notification(
                kind="grey_zone_digest",
                dedupe_key=DIGEST_DEDUPE_KEY,
                title="Grey zone catch-up digest",
                body="No historical grey-zone applications needed a catch-up alert.",
                status="acknowledged",
            )
        )
        db.commit()
        return False

    text = build_grey_zone_digest(entries)
    if not send_telegram_message(text):
        return False
    db.add(
        Notification(
            kind="grey_zone_digest",
            dedupe_key=DIGEST_DEDUPE_KEY,
            title="Grey zone catch-up digest",
            body=f"Sent a one-time digest for {len(entries)} historical grey-zone applications.",
            status="sent",
        )
    )
    db.commit()
    return True
