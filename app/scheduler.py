import asyncio
import logging

from app.config import settings
from app.autonomy import AgentOrchestrator
from app.djinni_submission import submit_ready_applications
from app.db import SessionLocal

logger = logging.getLogger(__name__)


async def autonomous_loop(stop_event: asyncio.Event) -> None:
    """Run the monitoring cycle at a configurable interval when explicitly enabled."""
    interval = max(1, settings.autonomous_poll_interval_minutes) * 60
    while not stop_event.is_set():
        db = SessionLocal()
        try:
            AgentOrchestrator(db).run_once()
            if settings.autonomous_auto_submit:
                await submit_ready_applications(db)
        except Exception:
            logger.exception("Autonomous agent cycle failed")
        finally:
            db.close()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue

