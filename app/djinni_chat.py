"""Read-only Djinni recruiter chat monitoring with Telegram alerts.

The monitor never replies in Djinni. It opens the authenticated inbox with the
dedicated Playwright profile, stores every observed message in PostgreSQL, and
sends a Telegram alert once for each new incoming message. Existing history is
baselined silently on the first successful poll so deploying the monitor does
not flood the chat with old conversations.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import DjinniChatMessage, DjinniChatMonitorState, DjinniChatThread
from app.sources.djinni_browser import (
    DjinniBrowserAdapter,
    DjinniBrowserConfig,
    DjinniChatMessageData,
    DjinniChatThreadInfo,
    djinni_browser_lock,
)
from app.telegram import send_telegram_message, telegram_configured

logger = logging.getLogger(__name__)

MAX_ALERT_BODY = 1400


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _truncate(value: str, limit: int = MAX_ALERT_BODY) -> str:
    text = value.strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def build_chat_message_alert(thread: DjinniChatThread | DjinniChatThreadInfo, message: DjinniChatMessage | DjinniChatMessageData) -> str:
    lines = [
        "💬 Новое сообщение на Djinni",
        f"Компания: {getattr(thread, 'company', None) or 'не указана'}",
        f"Рекрутер: {getattr(thread, 'recruiter', None) or 'не указан'}",
        f"Вакансия: {getattr(thread, 'vacancy_title', None) or 'не указана'}",
        f"От: {getattr(message, 'sender', None) or getattr(thread, 'recruiter', None) or 'рекрутер'}",
    ]
    sent_at_raw = getattr(message, "sent_at_raw", None)
    if sent_at_raw:
        lines.append(f"Время: {sent_at_raw}")
    lines.extend(["", _truncate(message.body or "(пустое сообщение)"), ""])
    url = getattr(thread, "url", None)
    if url:
        lines.append(f"Открыть чат: {url}")
    return "\n".join(lines)


def _monitor_state(db: Session) -> DjinniChatMonitorState:
    state = db.get(DjinniChatMonitorState, 1)
    if state is None:
        state = DjinniChatMonitorState(id=1)
        db.add(state)
        db.flush()
    return state


def _upsert_thread(db: Session, info: DjinniChatThreadInfo, now: datetime) -> tuple[DjinniChatThread, bool, bool]:
    thread = db.scalar(select(DjinniChatThread).where(DjinniChatThread.thread_id == info.thread_id))
    created = thread is None
    preview_changed = created or (thread.last_preview != info.preview if thread is not None else True)
    if thread is None:
        thread = DjinniChatThread(thread_id=info.thread_id)
        db.add(thread)
        db.flush()
    thread.url = info.url
    thread.company = info.company
    thread.recruiter = info.recruiter
    thread.vacancy_title = info.vacancy_title
    thread.last_preview = info.preview
    thread.last_preview_is_own = info.preview_is_own
    thread.last_checked_at = now
    return thread, created, preview_changed


async def sync_djinni_chat(
    db: Session,
    adapter: DjinniBrowserAdapter,
    *,
    force_full_sync: bool = False,
) -> dict[str, int]:
    """Synchronise the inbox once and send alerts for genuinely new messages."""
    now = _now()
    state = _monitor_state(db)
    baseline_mode = state.initialized_at is None
    full_sync = (
        force_full_sync
        or baseline_mode
        or state.last_full_sync_at is None
        or now - state.last_full_sync_at >= timedelta(minutes=max(1, settings.djinni_chat_full_sync_minutes))
    )

    candidate_name, threads = await adapter.fetch_chat_inbox()
    result = {
        "threads_seen": len(threads),
        "threads_scanned": 0,
        "messages_new": 0,
        "alerts_sent": 0,
        "alerts_pending": 0,
    }

    for info in threads:
        thread, created, preview_changed = _upsert_thread(db, info, now)
        # A changed inbox preview is a cheap signal that a new message exists.
        # Every full sync still opens all threads so an unchanged preview can
        # never hide a message permanently.
        if not (full_sync or preview_changed):
            continue
        result["threads_scanned"] += 1
        try:
            messages = await adapter.fetch_chat_messages(
                info.url,
                candidate_name=candidate_name,
                recruiter=info.recruiter,
            )
        except Exception:  # noqa: BLE001 - one broken thread must not stop the rest
            logger.exception("Djinni chat thread %s could not be read", info.thread_id)
            continue
        for message in messages:
            if db.scalar(select(DjinniChatMessage.id).where(DjinniChatMessage.external_id == message.message_id)) is not None:
                continue
            alert_required = (
                not baseline_mode
                and message.direction == "incoming"
                and telegram_configured()
            )
            db.add(
                DjinniChatMessage(
                    thread_id=info.thread_id,
                    external_id=message.message_id,
                    direction=message.direction,
                    sender=message.sender,
                    body=message.body,
                    sent_at_raw=message.sent_at_raw,
                    sent_at=message.sent_at,
                    alert_required=alert_required,
                    baseline=baseline_mode,
                )
            )
            result["messages_new"] += 1
            if message.direction == "incoming":
                thread.last_incoming_at = now

    if baseline_mode:
        state.initialized_at = now
        logger.info("Djinni chat monitor baseline completed: %s threads, %s messages", result["threads_seen"], result["messages_new"])
    if full_sync:
        state.last_full_sync_at = now
    db.commit()

    pending = db.execute(
        select(DjinniChatMessage, DjinniChatThread)
        .join(DjinniChatThread, DjinniChatThread.thread_id == DjinniChatMessage.thread_id)
        .where(
            DjinniChatMessage.alert_required.is_(True),
            DjinniChatMessage.notified_at.is_(None),
        )
        .order_by(DjinniChatMessage.id)
    ).all()
    result["alerts_pending"] = len(pending)
    for message, thread in pending:
        if send_telegram_message(build_chat_message_alert(thread, message)):
            message.notified_at = _now()
            result["alerts_sent"] += 1
        else:
            logger.warning("Djinni chat alert could not be delivered for message %s", message.external_id)
    db.commit()
    return result


async def poll_djinni_chat(db: Session, *, force_full_sync: bool = False) -> dict[str, int]:
    """Open the dedicated Djinni profile and synchronise chat in read-only mode."""
    if not settings.djinni_browser_enabled:
        return {"threads_seen": 0, "threads_scanned": 0, "messages_new": 0, "alerts_sent": 0, "alerts_pending": 0, "skipped": 1}
    config = DjinniBrowserConfig(
        profile_dir=settings.djinni_browser_profile_dir,
        base_url=settings.djinni_browser_base_url,
        headless=settings.djinni_browser_headless,
        timeout_seconds=settings.djinni_browser_timeout_seconds,
    )
    async with djinni_browser_lock():
        async with DjinniBrowserAdapter(config) as adapter:
            return await sync_djinni_chat(db, adapter, force_full_sync=force_full_sync)
