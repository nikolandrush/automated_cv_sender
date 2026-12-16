"""Telegram notifications for vacancies that should not be auto-submitted.

The notifier is intentionally best-effort: a missing bot token, an unreachable
Telegram API or a rejected message must never break the autonomous cycle. The
in-app Notification row remains the durable record.
"""

from __future__ import annotations

import logging

import httpx

from app.config import settings


logger = logging.getLogger(__name__)


def telegram_configured() -> bool:
    return bool(settings.telegram_enabled and settings.telegram_bot_token and settings.telegram_chat_id)


def build_vacancy_message(
    *,
    title: str,
    company: str | None,
    location: str | None,
    work_format: str | None,
    score: int,
    threshold: int,
    resume_profile: str,
    reason: str,
    url: str | None,
    platform: str = "djinni",
) -> str:
    details = " · ".join(filter(None, [location, work_format])) or "не указано"
    lines = [
        f"🔎 {platform.upper()}: {title}",
        f"Компания: {company or 'не указана'}",
        f"Локация: {details}",
        f"Score: {score}/100 (порог автоотправки: {threshold})",
        f"CV: {resume_profile}",
        f"Причина: {reason}",
    ]
    if url:
        lines.append(f"Ссылка: {url}")
    return "\n".join(lines)


def build_grey_zone_message(
    *,
    application_id: int,
    title: str,
    company: str | None,
    location: str | None,
    work_format: str | None,
    score: int,
    confidence: float,
    threshold: int,
    resume_profile: str,
    status: str,
    reason: str,
    url: str | None,
    platform: str = "djinni",
) -> str:
    details = " · ".join(filter(None, [location, work_format])) or "не указано"
    lines = [
        f"🟡 СЕРАЯ ЗОНА ({confidence * 100:.1f}%): {platform.upper()}",
        f"Вакансия: {title}",
        f"Компания: {company or 'не указана'}",
        f"Локация: {details}",
        f"Application: #{application_id} · статус: {status}",
        f"Score вакансии: {score}/100 (порог автоотправки: {threshold})",
        f"Уверенность matching: {confidence * 100:.1f}% (зона 0.50–0.79)",
        f"CV: {resume_profile}",
        f"Причина: {reason}",
    ]
    if url:
        lines.append(f"Ссылка: {url}")
    return "\n".join(lines)


def build_ineligible_review_message(
    *,
    title: str,
    company: str | None,
    location: str | None,
    work_format: str | None,
    score: int,
    missing_terms: list[str],
    url: str | None,
    platform: str = "djinni",
) -> str:
    """Surface a relevant vacancy that failed a hard evidence requirement.

    It is not auto-submitted because the candidate evidence does not cover every
    required term; the owner can decide whether to apply manually.
    """
    details = " · ".join(filter(None, [location, work_format])) or "не указано"
    lines = [
        f"🟠 НУЖНО РЕШЕНИЕ: {platform.upper()}",
        f"Вакансия: {title}",
        f"Компания: {company or 'не указана'}",
        f"Локация: {details}",
        f"Score: {score}/100",
        "Автоотклик не отправлен: нет подтверждённых фактов по требованиям.",
        f"Не хватает: {', '.join(missing_terms) or '—'}",
    ]
    if url:
        lines.append(f"Ссылка: {url}")
    lines.append("Можно откликнуться вручную, если опыт действительно подходит.")
    return "\n".join(lines)


def build_acknowledge_keyboard(notification_id: int) -> dict[str, object]:
    """An inline button that lets the user resolve a Notification from Telegram itself.

    Tapping it fires a ``callback_query`` with this ``callback_data``, which
    ``app.telegram_bot.poll_telegram_updates`` turns into the same acknowledge
    the web UI/API already does.
    """
    return {"inline_keyboard": [[{"text": "✅ Отметить решённым", "callback_data": f"ack:{notification_id}"}]]}


def _post_message(text: str, *, reply_markup: dict[str, object] | None = None, timeout_seconds: float = 10.0) -> dict[str, object] | None:
    if not telegram_configured():
        return None
    payload: dict[str, object] = {
        "chat_id": settings.telegram_chat_id,
        "text": text,
        "disable_web_page_preview": False,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json=payload,
            timeout=timeout_seconds,
        )
        if response.status_code >= 400:
            logger.error("Telegram rejected message: %s %s", response.status_code, response.text[:500])
            return None
        response.raise_for_status()
        data = response.json()
        return data if data.get("ok") else None
    except Exception:  # noqa: BLE001 - notifications must not stop the cycle
        logger.exception("Telegram notification failed")
        return None


def build_review_needed_message(
    *,
    title: str,
    company: str | None,
    location: str | None,
    work_format: str | None,
    reason: str,
    url: str | None,
    platform: str = "djinni",
) -> str:
    """Surface a vacancy where semantic CV matching could not pick a resume at all.

    These used to be silent (Notification row only, no Telegram message), so a
    vacancy could need a decision without the owner ever hearing about it.
    """
    details = " · ".join(filter(None, [location, work_format])) or "не указано"
    lines = [
        f"🟣 НУЖЕН ВЫБОР РЕЗЮМЕ: {platform.upper()}",
        f"Вакансия: {title}",
        f"Компания: {company or 'не указана'}",
        f"Локация: {details}",
        f"Причина: {reason}",
    ]
    if url:
        lines.append(f"Ссылка: {url}")
    return "\n".join(lines)


def send_telegram_message(text: str, *, timeout_seconds: float = 10.0) -> bool:
    """Send one message to the configured chat/channel.

    ``chat_id`` accepts a channel username (``@channel``), a numeric group id
    (negative number) or a numeric user id.
    """
    return _post_message(text, timeout_seconds=timeout_seconds) is not None


def send_telegram_message_with_button(text: str, *, notification_id: int, timeout_seconds: float = 10.0) -> int | None:
    """Send a message with an inline "✅ Отметить решённым" button and return its message_id.

    Returns ``None`` (and sends nothing) when Telegram is not configured or the
    send fails, matching ``send_telegram_message``'s best-effort contract.
    """
    data = _post_message(text, reply_markup=build_acknowledge_keyboard(notification_id), timeout_seconds=timeout_seconds)
    if data is None:
        return None
    return data.get("result", {}).get("message_id")


def answer_callback_query(callback_query_id: str, *, text: str | None = None, timeout_seconds: float = 10.0) -> bool:
    """Dismiss a Telegram button press with a short toast, so it stops showing "loading"."""
    if not telegram_configured():
        return False
    payload: dict[str, object] = {"callback_query_id": callback_query_id}
    if text:
        payload["text"] = text
    try:
        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/answerCallbackQuery",
            json=payload,
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        return bool(response.json().get("ok"))
    except Exception:  # noqa: BLE001 - must not break the poll loop
        logger.exception("Telegram answerCallbackQuery failed")
        return False


def clear_message_buttons(chat_id: int | str, message_id: int, *, timeout_seconds: float = 10.0) -> bool:
    """Remove the inline keyboard from a message once its notification is acknowledged."""
    if not telegram_configured():
        return False
    try:
        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/editMessageReplyMarkup",
            json={"chat_id": chat_id, "message_id": message_id, "reply_markup": {"inline_keyboard": []}},
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        return bool(response.json().get("ok"))
    except Exception:  # noqa: BLE001 - must not break the poll loop
        logger.exception("Telegram editMessageReplyMarkup failed")
        return False


def get_telegram_updates(*, offset: int | None = None, timeout_seconds: float = 10.0) -> list[dict[str, object]]:
    """Poll for new updates (only button presses are requested; see ``allowed_updates``)."""
    if not telegram_configured():
        return []
    params: dict[str, object] = {"timeout": 0, "allowed_updates": '["callback_query"]'}
    if offset is not None:
        params["offset"] = offset
    try:
        response = httpx.get(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/getUpdates",
            params=params,
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        return list(data.get("result") or []) if data.get("ok") else []
    except Exception:  # noqa: BLE001 - must not break the poll loop
        logger.exception("Telegram getUpdates failed")
        return []
