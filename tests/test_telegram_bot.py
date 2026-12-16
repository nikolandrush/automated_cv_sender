from sqlalchemy import delete

from app import telegram_bot
from app.db import SessionLocal
from app.models import Notification, TelegramBotState


def _clear_bot_state(db) -> None:
    db.execute(delete(TelegramBotState))
    db.commit()


def test_acknowledge_button_press_marks_the_notification_resolved(monkeypatch) -> None:
    db = SessionLocal()
    notification_id = None
    try:
        _clear_bot_state(db)
        notification = Notification(
            kind="vacancy_not_eligible",
            dedupe_key="vacancy_not_eligible:Button Test Role",
            title="djinni vacancy not eligible: Button Test Role",
            body="Score 60/100.",
            status="pending",
            telegram_message_id=555,
        )
        db.add(notification)
        db.commit()
        notification_id = notification.id

        answered: list[tuple[str, str | None]] = []
        cleared: list[tuple[object, int]] = []
        monkeypatch.setattr(
            telegram_bot,
            "get_telegram_updates",
            lambda offset=None: [
                {
                    "update_id": 100,
                    "callback_query": {
                        "id": "cbq1",
                        "data": f"ack:{notification_id}",
                        "message": {"chat": {"id": -1001}, "message_id": 555},
                    },
                }
            ],
        )
        monkeypatch.setattr(
            telegram_bot,
            "answer_callback_query",
            lambda callback_id, text=None: answered.append((callback_id, text)) or True,
        )
        monkeypatch.setattr(
            telegram_bot,
            "clear_message_buttons",
            lambda chat_id, message_id: cleared.append((chat_id, message_id)) or True,
        )

        result = telegram_bot.poll_telegram_updates(db)

        assert result == {"updates": 1, "acknowledged": 1}
        db.refresh(notification)
        assert notification.status == "acknowledged"
        assert notification.acknowledged_at is not None
        assert answered == [("cbq1", "Отмечено решённым ✅")]
        assert cleared == [(-1001, 555)]

        state = db.scalar(delete(TelegramBotState).returning(TelegramBotState.last_update_id))
        db.commit()
        assert state == 100
    finally:
        db.rollback()
        if notification_id is not None:
            db.execute(delete(Notification).where(Notification.id == notification_id))
        _clear_bot_state(db)
        db.commit()
        db.close()


def test_unknown_callback_data_is_answered_but_ignored(monkeypatch) -> None:
    db = SessionLocal()
    try:
        _clear_bot_state(db)
        answered: list[tuple[str, str | None]] = []
        monkeypatch.setattr(
            telegram_bot,
            "get_telegram_updates",
            lambda offset=None: [
                {"update_id": 1, "callback_query": {"id": "cbq2", "data": "something_else", "message": {}}}
            ],
        )
        monkeypatch.setattr(
            telegram_bot,
            "answer_callback_query",
            lambda callback_id, text=None: answered.append((callback_id, text)) or True,
        )
        monkeypatch.setattr(telegram_bot, "clear_message_buttons", lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not be called")))

        result = telegram_bot.poll_telegram_updates(db)
        assert result == {"updates": 1, "acknowledged": 0}
        assert answered == [("cbq2", "Неизвестная кнопка")]
    finally:
        db.rollback()
        _clear_bot_state(db)
        db.commit()
        db.close()
