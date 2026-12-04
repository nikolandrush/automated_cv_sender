from app import telegram


class _Response:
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
