from sqlalchemy import text

from app.autonomy import AUTONOMOUS_LOCK_KEY, AgentOrchestrator
from app.db import SessionLocal, engine


def test_run_once_holds_advisory_lock_for_the_whole_cycle(monkeypatch) -> None:
    db = SessionLocal()
    orchestrator = AgentOrchestrator(db)
    observed: dict[str, bool] = {}

    def probe() -> dict[str, bool]:
        with engine.connect() as other:
            observed["acquired"] = bool(other.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": AUTONOMOUS_LOCK_KEY}))
            if observed["acquired"]:
                other.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": AUTONOMOUS_LOCK_KEY})
        return {"probed": True}

    monkeypatch.setattr(orchestrator, "_run_locked", probe)
    try:
        assert orchestrator.run_once() == {"probed": True}
    finally:
        db.close()

    assert observed["acquired"] is False, "the cycle lock was not held on a dedicated connection"
    with engine.connect() as check:
        assert bool(check.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": AUTONOMOUS_LOCK_KEY})) is True
        check.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": AUTONOMOUS_LOCK_KEY})
