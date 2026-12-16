from sqlalchemy import delete

from app.db import SessionLocal
from app.models import Notification
from app.reports import build_hourly_report_text, collect_hourly_stats


def test_pending_vacancy_not_eligible_notification_recurs_until_acknowledged() -> None:
    db = SessionLocal()
    notification_id = None
    try:
        notification = Notification(
            kind="vacancy_not_eligible",
            dedupe_key="vacancy_not_eligible:Needs Decision Test Role",
            title="djinni vacancy not eligible: Needs Decision Test Role",
            body="Score 55/100. Missing required terms: kubernetes. https://djinni.co/jobs/4242/",
            status="pending",
            telegram_message_id=777,
        )
        db.add(notification)
        db.commit()
        notification_id = notification.id

        stats = collect_hourly_stats(db)
        assert stats.needs_decision >= 1
        assert any(f"#{notification_id} " in title for title in stats.needs_decision_titles)

        text = build_hourly_report_text(stats)
        assert "Ждут решения" in text
        assert f"#{notification_id} djinni vacancy not eligible: Needs Decision Test Role" in text

        notification.status = "acknowledged"
        db.commit()

        stats_after = collect_hourly_stats(db)
        assert not any(f"#{notification_id} " in title for title in stats_after.needs_decision_titles)
    finally:
        db.rollback()
        if notification_id is not None:
            db.execute(delete(Notification).where(Notification.id == notification_id))
            db.commit()
