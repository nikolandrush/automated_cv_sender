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


def send_telegram_message(text: str, *, timeout_seconds: float = 10.0) -> bool:
    """Send one message to the configured chat/channel.

    ``chat_id`` accepts a channel username (``@channel``), a numeric group id
    (negative number) or a numeric user id.
    """
    if not telegram_configured():
        return False
    try:
        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json={
                "chat_id": settings.telegram_chat_id,
                "text": text,
                "disable_web_page_preview": False,
            },
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        return bool(payload.get("ok"))
    except Exception:  # noqa: BLE001 - notifications must not stop the cycle
        logger.exception("Telegram notification failed")
        return False
