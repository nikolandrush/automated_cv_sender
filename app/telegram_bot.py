"""Turn Telegram button presses into the same acknowledge the web UI/API does.

No webhook is registered (this app has no public HTTPS endpoint); a short
interval poll of ``getUpdates`` is enough since the user only expects the
button to react within a few seconds.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Notification, TelegramBotState
from app.telegram import answer_callback_query, clear_message_buttons, get_telegram_updates


def _bot_state(db: Session) -> TelegramBotState:
    state = db.scalar(select(TelegramBotState))
    if state is None:
        state = TelegramBotState(last_update_id=None)
        db.add(state)
        db.flush()
    return state


def poll_telegram_updates(db: Session) -> dict[str, int]:
    """Fetch new Telegram updates once and apply every ``ack:<id>`` button press."""
    state = _bot_state(db)
    offset = state.last_update_id + 1 if state.last_update_id is not None else None
    updates = get_telegram_updates(offset=offset)
    acknowledged = 0
    for update in updates:
        update_id = update.get("update_id")
        if isinstance(update_id, int):
            state.last_update_id = max(state.last_update_id or 0, update_id)
        callback = update.get("callback_query")
        if not isinstance(callback, dict):
            continue
        callback_id = callback.get("id")
        data = str(callback.get("data") or "")
        if not data.startswith("ack:"):
            if callback_id:
                answer_callback_query(callback_id, text="Неизвестная кнопка")
            continue
        try:
            notification_id = int(data.removeprefix("ack:"))
        except ValueError:
            if callback_id:
                answer_callback_query(callback_id, text="Некорректная заявка")
            continue
        notification = db.get(Notification, notification_id)
        if notification is None:
            if callback_id:
                answer_callback_query(callback_id, text="Уведомление не найдено")
            continue
        was_pending = notification.status != "acknowledged"
        if was_pending:
            notification.status = "acknowledged"
            notification.acknowledged_at = datetime.utcnow()
            acknowledged += 1
        if callback_id:
            answer_callback_query(callback_id, text="Отмечено решённым ✅" if was_pending else "Уже было отмечено")
        message = callback.get("message")
        if isinstance(message, dict):
            chat = message.get("chat") or {}
            chat_id = chat.get("id")
            message_id = message.get("message_id")
            if chat_id is not None and message_id is not None:
                clear_message_buttons(chat_id, message_id)
    db.commit()
    return {"updates": len(updates), "acknowledged": acknowledged}
