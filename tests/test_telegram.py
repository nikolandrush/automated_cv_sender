from app import telegram


class _Response:
    status_code = 200
    text = '{"ok": true}'

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, bool]:
        return {"ok": True}


def test_vacancy_message_contains_score_threshold_and_reason() -> None:
    text = telegram.build_vacancy_message(
        title="Data Scientist",
        company="Acme",
        location="Ukraine",
        work_format="remote",
        score=72,
        threshold=80,
        resume_profile="ML Engineer",
        reason="score 72 ниже порога автоотправки 80",
        url="https://djinni.co/jobs/1/",
    )
    assert "Data Scientist" in text
    assert "Score: 72/100" in text
    assert "порог автоотправки: 80" in text
    assert "https://djinni.co/jobs/1/" in text


def test_send_skips_when_telegram_is_not_configured(monkeypatch) -> None:
    monkeypatch.setattr(telegram.settings, "telegram_enabled", False)
    monkeypatch.setattr(telegram.settings, "telegram_bot_token", "")
    monkeypatch.setattr(telegram.settings, "telegram_chat_id", "")
    assert telegram.send_telegram_message("hello") is False


def test_send_posts_to_the_configured_chat(monkeypatch) -> None:
    calls: list[dict[str, object]] = []

    def fake_post(url: str, json: dict[str, object], timeout: float) -> _Response:
        calls.append({"url": url, "json": json, "timeout": timeout})
        return _Response()

    monkeypatch.setattr(telegram.settings, "telegram_enabled", True)
    monkeypatch.setattr(telegram.settings, "telegram_bot_token", "123:abc")
    monkeypatch.setattr(telegram.settings, "telegram_chat_id", "@review_channel")
    monkeypatch.setattr(telegram.httpx, "post", fake_post)

    assert telegram.send_telegram_message("hello") is True
    assert calls[0]["url"] == "https://api.telegram.org/bot123:abc/sendMessage"
    assert calls[0]["json"]["chat_id"] == "@review_channel"
    assert calls[0]["json"]["text"] == "hello"


def test_send_with_button_attaches_the_acknowledge_keyboard_and_returns_message_id(monkeypatch) -> None:
    calls: list[dict[str, object]] = []

    class _ButtonResponse(_Response):
        def json(self) -> dict[str, object]:
            return {"ok": True, "result": {"message_id": 42}}

    def fake_post(url: str, json: dict[str, object], timeout: float) -> _ButtonResponse:
        calls.append({"url": url, "json": json, "timeout": timeout})
        return _ButtonResponse()

    monkeypatch.setattr(telegram.settings, "telegram_enabled", True)
    monkeypatch.setattr(telegram.settings, "telegram_bot_token", "123:abc")
    monkeypatch.setattr(telegram.settings, "telegram_chat_id", "@review_channel")
    monkeypatch.setattr(telegram.httpx, "post", fake_post)

    message_id = telegram.send_telegram_message_with_button("hello", notification_id=7)
    assert message_id == 42
    assert calls[0]["json"]["reply_markup"] == telegram.build_acknowledge_keyboard(7)
    assert calls[0]["json"]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == "ack:7"


def test_send_with_button_returns_none_when_not_configured(monkeypatch) -> None:
    monkeypatch.setattr(telegram.settings, "telegram_enabled", False)
    monkeypatch.setattr(telegram.settings, "telegram_bot_token", "")
    monkeypatch.setattr(telegram.settings, "telegram_chat_id", "")
    assert telegram.send_telegram_message_with_button("hello", notification_id=1) is None


def test_grey_zone_message_contains_confidence_and_status() -> None:
    text = telegram.build_grey_zone_message(
        application_id=77,
        title="AI Engineer",
        company="Acme",
        location="Ukraine",
        work_format="remote",
        score=72,
        confidence=0.63,
        threshold=80,
        resume_profile="Applied AI",
        status="draft",
        reason="score 72 ниже порога автоотправки 80",
        url="https://djinni.co/jobs/77/",
    )
    assert "СЕРАЯ ЗОНА (63.0%)" in text
    assert "Application: #77" in text
    assert "0.50–0.79" in text
    assert "https://djinni.co/jobs/77/" in text


def test_hourly_report_text_contains_all_counters() -> None:
    from datetime import datetime

    from app.reports import HourlyStats, build_hourly_report_text

    stats = HourlyStats(
        since=datetime(2026, 12, 11, 10, 0),
        until=datetime(2026, 12, 11, 11, 0),
        new_vacancies=12,
        new_postings=25,
        relevant_applications=4,
        grey_zone_applications=2,
        submitted=1,
        drafts=3,
        needs_attention=1,
        notifications=5,
        submitted_titles=("#9 Data Engineer",),
        chat_messages=3,
        grey_zone_active=11,
        manual_ready=2,
        manual_ready_titles=("#10 Senior AI/ML Engineer (DOU)", "#15 AI/ML Engineer (DOU)"),
    )
    text = build_hourly_report_text(stats)
    assert "Новых вакансий: 12" in text
    assert "Релевантных (создано заявок): 4" in text
    assert "серой зоне 0.50–0.79: 2 новых · 11 активных" in text
    assert "Отправлено заявок: 1" in text
    assert "Новых входящих сообщений Djinni: 3" in text
    assert "Готовы к отправке вручную: 2" in text
    assert "#9 Data Engineer" in text
    assert "#10 Senior AI/ML Engineer (DOU)" in text
    assert "Ожидают ручной отправки:" in text
