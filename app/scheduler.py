import asyncio
import logging
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.autonomy import AgentOrchestrator
from app.djinni_chat import poll_djinni_chat
from app.djinni_submission import submit_ready_applications
from app.db import SessionLocal
from app.reports import send_hourly_report
from app.telegram import telegram_configured
from app.telegram_bot import poll_telegram_updates
from app.workatastartup_chat import poll_workatastartup_chat
from app.workatastartup_submission import submit_ready_applications as submit_ready_workatastartup_applications

logger = logging.getLogger(__name__)


def _seconds_until_next_hour() -> float:
    now = datetime.now(timezone.utc)
    next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    return max(1.0, (next_hour - now).total_seconds())


async def autonomous_loop(stop_event: asyncio.Event) -> None:
    """Run the monitoring cycle at a configurable interval when explicitly enabled."""
    interval = max(1, settings.autonomous_poll_interval_minutes) * 60
    while not stop_event.is_set():
        db = SessionLocal()
        try:
            AgentOrchestrator(db).run_once()
            if settings.autonomous_auto_submit:
                await submit_ready_applications(db)
                await submit_ready_workatastartup_applications(db)
        except Exception:
            logger.exception("Autonomous agent cycle failed")
        finally:
            db.close()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue



async def djinni_chat_loop(stop_event: asyncio.Event) -> None:
    """Poll Djinni recruiter chats and alert Telegram about new messages.

    Runs independently from the vacancy cycle so a message can be surfaced
    within about a minute instead of waiting for the next ingestion run.
    """
    if not (settings.djinni_browser_enabled and settings.djinni_chat_monitor_enabled):
        return
    interval = max(15, settings.djinni_chat_poll_seconds)
    while not stop_event.is_set():
        db = SessionLocal()
        try:
            result = await poll_djinni_chat(db)
            if result.get("alerts_sent") or result.get("messages_new"):
                logger.info("Djinni chat poll: %s", result)
        except Exception:
            logger.exception("Djinni chat poll failed")
        finally:
            db.close()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
        except asyncio.CancelledError:
            break


async def workatastartup_chat_loop(stop_event: asyncio.Event) -> None:
    """Poll Work at a Startup conversations and alert Telegram about new messages."""
    if not (settings.workatastartup_browser_enabled and settings.workatastartup_chat_monitor_enabled):
        return
    interval = max(15, settings.workatastartup_chat_poll_seconds)
    while not stop_event.is_set():
        db = SessionLocal()
        try:
            result = await poll_workatastartup_chat(db)
            if result.get("alerts_sent") or result.get("messages_new"):
                logger.info("Work at a Startup chat poll: %s", result)
        except Exception:
            logger.exception("Work at a Startup chat poll failed")
        finally:
            db.close()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
        except asyncio.CancelledError:
            break


async def workatastartup_backfill_loop(stop_event: asyncio.Event) -> None:
    """Periodically scan Work at a Startup for new AI engineering jobs at funded startups."""
    if not (settings.workatastartup_browser_enabled and settings.workatastartup_backfill_enabled):
        return
    interval = max(1, settings.workatastartup_backfill_interval_minutes) * 60
    while not stop_event.is_set():
        db = SessionLocal()
        try:
            result = await AgentOrchestrator(db).run_workatastartup_backfill()
            logger.info("Work at a Startup backfill: %s", result)
        except Exception:
            logger.exception("Work at a Startup backfill failed")
        finally:
            db.close()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
        except asyncio.CancelledError:
            break


async def telegram_updates_loop(stop_event: asyncio.Event) -> None:
    """Poll for "✅ Отметить решённым" button presses under Telegram messages.

    Short-interval short-poll instead of a webhook, since this app has no
    public HTTPS endpoint for Telegram to call.
    """
    if not telegram_configured():
        return
    interval = max(2, settings.telegram_updates_poll_seconds)
    while not stop_event.is_set():
        db = SessionLocal()
        try:
            poll_telegram_updates(db)
        except Exception:
            logger.exception("Telegram updates poll failed")
        finally:
            db.close()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
        except asyncio.CancelledError:
            break


async def hourly_report_loop(stop_event: asyncio.Event) -> None:
    """Send the previous hour's Telegram statistics at the top of every hour."""
    if not settings.telegram_hourly_report_enabled:
        return
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=_seconds_until_next_hour())
        except asyncio.TimeoutError:
            db = SessionLocal()
            try:
                send_hourly_report(db)
            except Exception:
                logger.exception("Hourly Telegram report failed")
            finally:
                db.close()
        except asyncio.CancelledError:
            break
