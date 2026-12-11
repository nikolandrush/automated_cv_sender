import asyncio
from datetime import datetime

from sqlalchemy import delete

from app import djinni_chat
from app.db import SessionLocal
from app.models import DjinniChatMessage, DjinniChatMonitorState, DjinniChatThread
from app.sources.djinni_browser import (
    DjinniChatMessageData,
    DjinniChatThreadInfo,
    parse_djinni_chat_message,
    parse_djinni_chat_thread,
    parse_djinni_sent_at,
)


def test_parse_ukrainian_chat_timestamp() -> None:
    assert parse_djinni_sent_at("11 гру 2026 11:24") == datetime(2026, 12, 11, 11, 24)
    assert parse_djinni_sent_at("10 січ 2026 09:05") == datetime(2026, 1, 10, 9, 5)
    assert parse_djinni_sent_at("not a date") is None


def test_thread_payload_builds_direct_last_message_url() -> None:
    thread = parse_djinni_chat_thread(
        {
            "thread_id": "27587298",
            "url": "/my/inbox/27587298/#last",
            "company": "N-iX",
            "recruiter": "Iryna",
            "title": "Middle AI/ML Engineer",
            "preview": "Ви: доброго)",
            "preview_is_own": True,
        }
    )
    assert thread.url == "https://djinni.co/my/inbox/27587298/#last"
    assert thread.company == "N-iX"
    assert thread.recruiter == "Iryna"
    assert thread.preview_is_own is True


def test_message_direction_uses_candidate_and_recruiter_names() -> None:
    outgoing = parse_djinni_chat_message(
        {"message_id": "1", "sender": "Андрушок", "body": "Hello", "outgoing": False},
        candidate_name="Андрушок Микола",
        recruiter="Iryna",
    )
    incoming = parse_djinni_chat_message(
        {"message_id": "2", "sender": "Iryna", "body": "Hi", "outgoing": False},
        candidate_name="Андрушок Микола",
        recruiter="Iryna",
    )
    assert outgoing.direction == "outgoing"
    assert incoming.direction == "incoming"


def test_alert_contains_thread_context_and_chat_link() -> None:
    thread = DjinniChatThreadInfo(
        thread_id="27587298",
        url="https://djinni.co/my/inbox/27587298/#last",
        company="N-iX",
        recruiter="Iryna",
        vacancy_title="Middle AI/ML Engineer",
    )
    message = DjinniChatMessageData(
        message_id="72185710",
        direction="incoming",
        sender="Iryna",
        body="Добрий день, є декілька запитань.",
        sent_at_raw="11 гру 2026 11:24",
    )
    text = djinni_chat.build_chat_message_alert(thread, message)
    assert "Новое сообщение на Djinni" in text
    assert "N-iX" in text
    assert "Iryna" in text
    assert "Middle AI/ML Engineer" in text
    assert "https://djinni.co/my/inbox/27587298/#last" in text


class _FakeAdapter:
    def __init__(self, thread: DjinniChatThreadInfo, messages: list[DjinniChatMessageData]) -> None:
        self.thread = thread
        self.messages = messages

    async def fetch_chat_inbox(self):
        return "Андрушок Микола", [self.thread]

    async def fetch_chat_messages(self, thread_url, *, candidate_name=None, recruiter=None):
        return list(self.messages)


def test_sync_baselines_history_then_alerts_only_new_incoming_messages(monkeypatch) -> None:
    sent: list[str] = []

    async def scenario():
        db = SessionLocal()
        try:
            db.execute(delete(DjinniChatMessage))
            db.execute(delete(DjinniChatThread))
            db.execute(delete(DjinniChatMonitorState))
            db.commit()

            thread = DjinniChatThreadInfo(
                thread_id="test-thread-chat",
                url="https://djinni.co/my/inbox/test-thread-chat/#last",
                company="Acme",
                recruiter="Recruiter",
                vacancy_title="AI Engineer",
                preview="Ви: hello",
                preview_is_own=True,
            )
            outgoing = DjinniChatMessageData(
                message_id="test-msg-1",
                direction="outgoing",
                sender="Андрушок",
                body="hello",
            )
            adapter = _FakeAdapter(thread, [outgoing])

            monkeypatch.setattr(djinni_chat, "telegram_configured", lambda: True)
            monkeypatch.setattr(djinni_chat, "send_telegram_message", lambda text: sent.append(text) or True)

            first = await djinni_chat.sync_djinni_chat(db, adapter)
            assert first["alerts_sent"] == 0
            assert first["messages_new"] == 1

            incoming = DjinniChatMessageData(
                message_id="test-msg-2",
                direction="incoming",
                sender="Recruiter",
                body="Are you available?",
                sent_at_raw="11 гру 2026 11:24",
            )
            adapter.thread = DjinniChatThreadInfo(
                thread_id=thread.thread_id,
                url=thread.url,
                company=thread.company,
                recruiter=thread.recruiter,
                vacancy_title=thread.vacancy_title,
                preview="Are you available?",
                preview_is_own=False,
            )
            adapter.messages = [outgoing, incoming]

            second = await djinni_chat.sync_djinni_chat(db, adapter)
            assert second["messages_new"] == 1
            assert second["alerts_sent"] == 1
            assert len(sent) == 1
            assert "Are you available?" in sent[0]

            third = await djinni_chat.sync_djinni_chat(db, adapter)
            assert third["messages_new"] == 0
            assert third["alerts_sent"] == 0
            assert len(sent) == 1

            rows = list(db.query(DjinniChatMessage).filter(DjinniChatMessage.thread_id == thread.thread_id))
            assert {row.direction for row in rows} == {"incoming", "outgoing"}
            assert all(row.notified_at is not None for row in rows if row.direction == "incoming")
        finally:
            db.execute(delete(DjinniChatMessage))
            db.execute(delete(DjinniChatThread))
            db.execute(delete(DjinniChatMonitorState))
            db.commit()
            db.close()

    asyncio.run(scenario())
