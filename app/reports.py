"""Periodic Telegram reports built from the durable PostgreSQL audit trail."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.grey_zone import ACTIVE_STATUSES, parse_confidence
from app.models import Application, DjinniChatMessage, Notification, Vacancy, VacancyPosting
from app.telegram import send_telegram_message


_SCORE_RE = re.compile(r"(?:^|[^A-Za-z0-9_])score=(\d+)")
_CONFIDENCE_RE = re.compile(r"(?:^|[^A-Za-z0-9_])match_confidence=([0-9.]+)")


@dataclass(frozen=True)
class HourlyStats:
    since: datetime
    until: datetime
    new_vacancies: int
    new_postings: int
    relevant_applications: int
    grey_zone_applications: int
    submitted: int
    drafts: int
    needs_attention: int
    notifications: int
    submitted_titles: tuple[str, ...]
    chat_messages: int = 0
    grey_zone_active: int = 0
    manual_ready: int = 0
    manual_ready_titles: tuple[str, ...] = ()
    needs_decision: int = 0
    needs_decision_titles: tuple[str, ...] = ()


def _naive_utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _confidence(notes: str | None) -> float | None:
    match = _CONFIDENCE_RE.search(notes or "")
    return float(match.group(1)) if match else None


def collect_hourly_stats(
    db: Session,
    *,
    since: datetime | None = None,
    until: datetime | None = None,
    grey_zone_min: float = 0.5,
    grey_zone_max: float = 0.79,
) -> HourlyStats:
    until = until or _naive_utc_now()
    since = since or (until - timedelta(hours=1))
    in_period = lambda column: (column >= since, column < until)  # noqa: E731
    new_vacancies = int(db.scalar(select(func.count()).select_from(Vacancy).where(*in_period(Vacancy.created_at))) or 0)
    new_postings = int(db.scalar(select(func.count()).select_from(VacancyPosting).where(*in_period(VacancyPosting.first_seen_at))) or 0)
    applications = list(db.scalars(select(Application).where(*in_period(Application.created_at))))
    relevant = len(applications)
    grey = sum(1 for app in applications if (confidence := _confidence(app.notes)) is not None and grey_zone_min <= confidence <= grey_zone_max)
    active_applications = list(db.scalars(select(Application).where(Application.status.in_(ACTIVE_STATUSES))))
    grey_active = sum(
        1
        for app in active_applications
        if (confidence := parse_confidence(app.notes)) is not None and grey_zone_min <= confidence <= grey_zone_max
    )
    drafts = sum(1 for app in applications if app.status == "draft")
    needs_attention = sum(1 for app in applications if app.status == "needs_attention")
    submitted = int(db.scalar(select(func.count()).select_from(Application).where(*in_period(Application.submitted_at))) or 0)
    notifications = int(db.scalar(select(func.count()).select_from(Notification).where(*in_period(Notification.created_at))) or 0)
    chat_messages = int(
        db.scalar(
            select(func.count())
            .select_from(DjinniChatMessage)
            .where(
                *in_period(DjinniChatMessage.created_at),
                DjinniChatMessage.direction == "incoming",
                DjinniChatMessage.baseline.is_(False),
            )
        )
        or 0
    )
    submitted_rows = db.execute(
        select(Application.id, Vacancy.role_title)
        .join(Vacancy, Vacancy.id == Application.vacancy_id)
        .where(*in_period(Application.submitted_at))
        .order_by(Application.submitted_at.desc())
        .limit(8)
    ).all()
    titles = tuple(f"#{application_id} {title}" for application_id, title in submitted_rows)
    # Sources without a submission adapter (currently DOU) stay in
    # ready_for_submission until a human sends them. Surface them explicitly so
    # they do not disappear from a report that only lists actual submissions.
    manual_ready_rows = db.execute(
        select(Application.id, Vacancy.role_title, Application.submission_platform)
        .join(Vacancy, Vacancy.id == Application.vacancy_id)
        .where(
            Application.status == "ready_for_submission",
            Application.submission_platform != "djinni",
        )
        .order_by(Application.created_at.desc())
        .limit(10)
    ).all()
    manual_ready_titles = tuple(
        f"#{application_id} {title} ({platform.upper()})"
        for application_id, title, platform in manual_ready_rows
    )
    # These accumulate until acknowledged, either by tapping "✅ Отметить
    # решённым" under the Telegram message itself or via POST
    # /api/notifications/{id}/acknowledge. Only notifications that actually
    # reached Telegram (telegram_message_id is set) count here: most
    # "vacancy_not_eligible" rows never crossed the review-score threshold and
    # were never shown to anyone, so counting every one of them turned this
    # into noise instead of a real queue.
    needs_decision_rows = list(
        db.scalars(
            select(Notification)
            .where(
                Notification.kind.in_(("vacancy_not_eligible", "resume_selection_required", "grey_zone_vacancy")),
                Notification.status == "pending",
                Notification.telegram_message_id.isnot(None),
            )
            .order_by(Notification.created_at.desc())
        )
    )
    needs_decision_titles = tuple(f"#{row.id} {row.title}" for row in needs_decision_rows[:10])
    return HourlyStats(
        since=since,
        until=until,
        new_vacancies=new_vacancies,
        new_postings=new_postings,
        relevant_applications=relevant,
        grey_zone_applications=grey,
        submitted=submitted,
        drafts=drafts,
        needs_attention=needs_attention,
        notifications=notifications,
        submitted_titles=titles,
        chat_messages=chat_messages,
        grey_zone_active=grey_active,
        manual_ready=len(manual_ready_rows),
        manual_ready_titles=manual_ready_titles,
        needs_decision=len(needs_decision_rows),
        needs_decision_titles=needs_decision_titles,
    )


def build_hourly_report_text(stats: HourlyStats) -> str:
    lines = [
        "📊 Отчёт за час",
        f"Период: {stats.since:%d.%m %H:%M}–{stats.until:%H:%M} UTC",
        "",
        f"🆕 Новых вакансий: {stats.new_vacancies}",
        f"📥 Новых публикаций: {stats.new_postings}",
        f"🎯 Релевантных (создано заявок): {stats.relevant_applications}",
        f"🟡 В серой зоне 0.50–0.79: {stats.grey_zone_applications} новых · {stats.grey_zone_active} активных",
        f"✅ Отправлено заявок: {stats.submitted}",
        f"📝 Draft: {stats.drafts}",
        f"⚠️ Needs attention: {stats.needs_attention}",
        f"🔔 Новых уведомлений: {stats.notifications}",
        f"💬 Новых входящих сообщений Djinni: {stats.chat_messages}",
        f"📨 Готовы к отправке вручную: {stats.manual_ready}",
        f"🟠 Ждут решения (не прошли жёсткий фильтр): {stats.needs_decision}",
    ]
    if stats.submitted_titles:
        lines.extend(["", "Отправленные:", *[f"• {title}" for title in stats.submitted_titles]])
    if stats.manual_ready_titles:
        lines.extend(["", "Ожидают ручной отправки:", *[f"• {title}" for title in stats.manual_ready_titles]])
    if stats.needs_decision_titles:
        lines.extend([
            "",
            "Ждут решения (отметить решённым: POST /api/notifications/{id}/acknowledge, либо кнопкой в веб-интерфейсе):",
            *[f"• {title}" for title in stats.needs_decision_titles],
        ])
        if stats.needs_decision > len(stats.needs_decision_titles):
            lines.append(f"… и ещё {stats.needs_decision - len(stats.needs_decision_titles)}.")
    return "\n".join(lines)


def send_hourly_report(db: Session, *, since: datetime | None = None, until: datetime | None = None) -> bool:
    stats = collect_hourly_stats(db, since=since, until=until)
    return send_telegram_message(build_hourly_report_text(stats))
