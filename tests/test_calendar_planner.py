from datetime import datetime, timedelta

from app.calendar_planner import CalendarEvent, InterviewSlot, PlannerSettings, evaluate_slot


def test_rejects_interview_without_ten_hours_preparation() -> None:
    received = datetime(2026, 12, 1, 9, 0)
    slot = InterviewSlot(received + timedelta(hours=4), received + timedelta(hours=5), "Interview", "Applied AI", 1)
    decision = evaluate_slot(received, slot, [])
    assert not decision.can_book


def test_accepts_free_slot_with_preparation_time() -> None:
    received = datetime(2026, 12, 1, 9, 0)
    slot = InterviewSlot(received + timedelta(hours=10), received + timedelta(hours=11), "Interview", "Applied AI", 1)
    assert evaluate_slot(received, slot, []).can_book


def test_rejects_calendar_overlap() -> None:
    received = datetime(2026, 12, 1, 9, 0)
    slot = InterviewSlot(received + timedelta(hours=10), received + timedelta(hours=11), "Interview", "Applied AI", 1)
    event = CalendarEvent(received + timedelta(hours=10, minutes=30), received + timedelta(hours=12), "Important event")
    assert not evaluate_slot(received, slot, [event]).can_book


def test_same_topic_uses_ten_minute_gap() -> None:
    received = datetime(2026, 12, 1, 9, 0)
    slot = InterviewSlot(received + timedelta(hours=10), received + timedelta(hours=11), "Interview 2", "Applied AI", 1)
    event = CalendarEvent(received + timedelta(hours=8), received + timedelta(hours=9, minutes=45), "Interview 1", "Applied AI", 1)
    decision = evaluate_slot(received, slot, [event])
    assert decision.can_book
    assert decision.same_topic_group


def test_different_topic_requires_configured_five_hour_gap() -> None:
    received = datetime(2026, 12, 1, 9, 0)
    slot = InterviewSlot(received + timedelta(hours=12), received + timedelta(hours=13), "Infrastructure interview", "ML Infrastructure", 2)
    event = CalendarEvent(received + timedelta(hours=10), received + timedelta(hours=11), "Agentic interview", "Agentic AI", 1)
    decision = evaluate_slot(received, slot, [event])
    assert not decision.can_book
    assert "5 hours" in decision.reason


def test_planner_settings_are_independent() -> None:
    received = datetime(2026, 12, 1, 9, 0)
    slot = InterviewSlot(received + timedelta(hours=8), received + timedelta(hours=9), "Interview", "Applied AI", 1)
    decision = evaluate_slot(received, slot, [], PlannerSettings(minimum_preparation_hours=7, same_topic_gap_minutes=15, different_topic_gap_hours=3))
    assert decision.can_book

