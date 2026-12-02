from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from app.config import settings


@dataclass(frozen=True)
class CalendarEvent:
    starts_at: datetime
    ends_at: datetime
    title: str
    topic: str | None = None
    resume_profile_id: int | None = None


@dataclass(frozen=True)
class InterviewSlot:
    starts_at: datetime
    ends_at: datetime
    title: str
    topic: str
    resume_profile_id: int | None = None


@dataclass(frozen=True)
class BookingDecision:
    can_book: bool
    reason: str
    same_topic_group: bool = False


@dataclass(frozen=True)
class PlannerSettings:
    minimum_preparation_hours: int = settings.interview_min_prep_hours
    same_topic_gap_minutes: int = settings.interview_same_topic_gap_minutes
    different_topic_gap_hours: int = settings.interview_different_topic_gap_hours


class CalendarProvider(Protocol):
    def list_events(self, starts_at: datetime, ends_at: datetime) -> list[CalendarEvent]: ...
    def create_event(self, slot: InterviewSlot) -> str: ...
    def update_event(self, external_event_id: str, slot: InterviewSlot) -> None: ...
    def delete_event(self, external_event_id: str) -> None: ...


def evaluate_slot(received_at: datetime, slot: InterviewSlot, existing_events: list[CalendarEvent], planner: PlannerSettings | None = None) -> BookingDecision:
    planner = planner or PlannerSettings()
    if slot.starts_at < received_at + timedelta(hours=planner.minimum_preparation_hours):
        return BookingDecision(False, f"Interview must be at least {planner.minimum_preparation_hours} hours after the offer was received")
    same_topic_group = False
    for event in existing_events:
        overlaps = slot.starts_at < event.ends_at and event.starts_at < slot.ends_at
        if overlaps:
            return BookingDecision(False, f"Calendar conflict with existing event: {event.title}")
        if event.ends_at <= slot.starts_at and event.topic is not None:
            gap = slot.starts_at - event.ends_at
            same_group = event.topic == slot.topic and event.resume_profile_id == slot.resume_profile_id
            same_topic_group = same_topic_group or same_group
            required_gap = timedelta(minutes=planner.same_topic_gap_minutes) if same_group else timedelta(hours=planner.different_topic_gap_hours)
            if gap < required_gap:
                return BookingDecision(False, f"At least {required_gap.total_seconds() / 3600:g} hours is required between different interview directions" if not same_group else f"At least {planner.same_topic_gap_minutes} minutes is required between interviews in the same topic group", same_group)
    return BookingDecision(True, "Slot satisfies preparation and conflict rules", same_topic_group)
