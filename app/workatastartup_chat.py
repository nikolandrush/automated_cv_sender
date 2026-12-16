"""Read-only Work at a Startup inbox monitoring with Telegram alerts.

The monitor never replies on the site. It opens the authenticated inbox with
the dedicated Playwright profile, stores every observed message in
PostgreSQL, and sends a Telegram alert once for each new incoming message.
Existing history is baselined silently on the first successful poll so
deploying the monitor does not flood the chat with old conversations.

Per-message extraction here is best-effort (see
``WorkAtStartupBrowserAdapter.fetch_conversation_messages``): the account had
no real conversations yet when this was written, so each conversation's
visible text is treated as a single incoming message rather than parsed into
individual bubbles.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import WorkAtStartupChatMessage, WorkAtStartupChatMonitorState, WorkAtStartupChatThread
from app.sources.workatastartup_browser import (
    WorkAtStartupBrowserAdapter,
    WorkAtStartupBrowserConfig,
    WorkAtStartupMessageData,
    WorkAtStartupThreadInfo,
    workatastartup_browser_lock,
)
from app.telegram import send_telegram_message, telegram_configured

logger = logging.getLogger(__name__)

MAX_ALERT_BODY = 1400


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _truncate(value: str, limit: int = MAX_ALERT_BODY) -> str:
    text = value.strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def build_chat_message_alert(thread: WorkAtStartupChatThread | WorkAtStartupThreadInfo, message: WorkAtStartupChatMessage | WorkAtStartupMessageData) -> str:
    lines = [
        "💬 Новое сообщение на Work at a Startup",
        f"Компания: {getattr(thread, 'company', None) or 'не указана'}",
    ]
    lines.extend(["", _truncate(message.body or "(пустое сообщение)"), ""])
    url = getattr(thread, "url", None)
    if url:
        lines.append(f"Открыть чат: {url}")
    return "\n".join(lines)


def _monitor_state(db: Session) -> WorkAtStartupChatMonitorState:
    state = db.get(WorkAtStartupChatMonitorState, 1)
    if state is None:
        state = WorkAtStartupChatMonitorState(id=1)
        db.add(state)
        db.flush()
    return state


def _upsert_thread(db: Session, info: WorkAtStartupThreadInfo, now: datetime) -> tuple[WorkAtStartupChatThread, bool, bool]:
    thread = db.scalar(select(WorkAtStartupChatThread).where(WorkAtStartupChatThread.thread_id == info.thread_id))
    created = thread is None
    preview_changed = created or (thread.last_preview != info.preview if thread is not None else True)
    if thread is None:
        thread = WorkAtStartupChatThread(thread_id=info.thread_id)
        db.add(thread)
        db.flush()
    thread.url = info.url
    thread.company = info.company
    thread.last_preview = info.preview
    thread.last_checked_at = now
    return thread, created, preview_changed


async def sync_workatastartup_chat(
    db: Session,
    adapter: WorkAtStartupBrowserAdapter,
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

    threads = await adapter.fetch_inbox()
    result = {
        "threads_seen": len(threads),
        "threads_scanned": 0,
        "messages_new": 0,
        "alerts_sent": 0,
        "alerts_pending": 0,
    }

    for info in threads:
        thread, created, preview_changed = _upsert_thread(db, info, now)
        if not (full_sync or preview_changed):
            continue
        result["threads_scanned"] += 1
        try:
            messages = await adapter.fetch_conversation_messages(info.url)
        except Exception:  # noqa: BLE001 - one broken thread must not stop the rest
            logger.exception("Work at a Startup thread %s could not be read", info.thread_id)
            continue
        for message in messages:
            if db.scalar(select(WorkAtStartupChatMessage.id).where(WorkAtStartupChatMessage.external_id == message.message_id)) is not None:
                continue
            alert_required = (
                not baseline_mode
                and message.direction == "incoming"
                and telegram_configured()
            )
            db.add(
                WorkAtStartupChatMessage(
                    thread_id=info.thread_id,
                    external_id=message.message_id,
                    direction=message.direction,
                    sender=message.sender,
                    body=message.body,
                    sent_at_raw=message.sent_at_raw,
                    alert_required=alert_required,
                    baseline=baseline_mode,
                )
            )
            result["messages_new"] += 1
            if message.direction == "incoming":
                thread.last_incoming_at = now

    if baseline_mode:
        state.initialized_at = now
        logger.info("Work at a Startup chat monitor baseline completed: %s threads, %s messages", result["threads_seen"], result["messages_new"])
    if full_sync:
        state.last_full_sync_at = now
    db.commit()

    pending = db.execute(
        select(WorkAtStartupChatMessage, WorkAtStartupChatThread)
        .join(WorkAtStartupChatThread, WorkAtStartupChatThread.thread_id == WorkAtStartupChatMessage.thread_id)
        .where(
            WorkAtStartupChatMessage.alert_required.is_(True),
            WorkAtStartupChatMessage.notified_at.is_(None),
        )
        .order_by(WorkAtStartupChatMessage.id)
    ).all()
    result["alerts_pending"] = len(pending)
    for message, thread in pending:
        if send_telegram_message(build_chat_message_alert(thread, message)):
            message.notified_at = _now()
            result["alerts_sent"] += 1
        else:
            logger.warning("Work at a Startup chat alert could not be delivered for message %s", message.external_id)
    db.commit()
    return result


async def poll_workatastartup_chat(db: Session, *, force_full_sync: bool = False) -> dict[str, int]:
    """Open the dedicated Work at a Startup profile and synchronise chat in read-only mode."""
    if not settings.workatastartup_browser_enabled:
        return {"threads_seen": 0, "threads_scanned": 0, "messages_new": 0, "alerts_sent": 0, "alerts_pending": 0, "skipped": 1}
    config = WorkAtStartupBrowserConfig(
        profile_dir=settings.workatastartup_browser_profile_dir,
        base_url=settings.workatastartup_browser_base_url,
        headless=settings.workatastartup_browser_headless,
        timeout_seconds=settings.workatastartup_browser_timeout_seconds,
    )
    async with workatastartup_browser_lock():
        async with WorkAtStartupBrowserAdapter(config) as adapter:
            return await sync_workatastartup_chat(db, adapter, force_full_sync=force_full_sync)
