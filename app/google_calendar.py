"""Google Calendar OAuth and provider integration.

Credentials and refresh tokens stay outside the repository. The provider is
deliberately small and implements the existing CalendarProvider contract.
"""

from __future__ import annotations

import json
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.calendar_planner import CalendarEvent, InterviewSlot


CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.events"


class GoogleCalendarConfigurationError(RuntimeError):
    pass


class GoogleCalendarAuthorizationError(RuntimeError):
    pass


def _load_google_modules() -> tuple[Any, Any, Any, Any]:
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import Flow
        from googleapiclient.discovery import build
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise GoogleCalendarConfigurationError(
            "Google Calendar dependencies are not installed"
        ) from exc
    return Request, Credentials, Flow, build


class GoogleCalendarProvider:
    def __init__(
        self,
        *,
        client_secrets_path: str,
        token_path: str = ".runtime/google-calendar-token.json",
        redirect_uri: str = "http://127.0.0.1:8000/api/calendar/oauth/callback",
        calendar_id: str = "primary",
    ) -> None:
        self.client_secrets_path = Path(client_secrets_path).expanduser()
        self.token_path = Path(token_path).expanduser()
        self.redirect_uri = redirect_uri
        self.calendar_id = calendar_id

    def _validate_config(self) -> None:
        if not self.client_secrets_path.is_file():
            raise GoogleCalendarConfigurationError(
                f"Google OAuth client secrets file not found: {self.client_secrets_path}"
            )

    def _load_credentials(self) -> Any | None:
        self._validate_config()
        _request, credentials_cls, _flow, _build = _load_google_modules()
        if not self.token_path.is_file():
            return None
        try:
            credentials = credentials_cls.from_authorized_user_file(
                str(self.token_path), [CALENDAR_SCOPE]
            )
        except (ValueError, json.JSONDecodeError) as exc:
            raise GoogleCalendarAuthorizationError("Stored Google Calendar token is invalid") from exc
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(_request())
            self._save_credentials(credentials)
        return credentials if credentials.valid else None

    def _save_credentials(self, credentials: Any) -> None:
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        self.token_path.write_text(credentials.to_json(), encoding="utf-8")
        os.chmod(self.token_path, 0o600)

    def is_authorized(self) -> bool:
        return self._load_credentials() is not None

    def authorization_url(self, state: str) -> str:
        self._validate_config()
        _request, _credentials, flow_cls, _build = _load_google_modules()
        flow = flow_cls.from_client_secrets_file(
            str(self.client_secrets_path), scopes=[CALENDAR_SCOPE], redirect_uri=self.redirect_uri
        )
        url, _ = flow.authorization_url(
            access_type="offline", include_granted_scopes="true", state=state, prompt="consent"
        )
        return url

    def complete_authorization(self, code: str, state: str | None = None) -> None:
        self._validate_config()
        _request, _credentials, flow_cls, _build = _load_google_modules()
        flow = flow_cls.from_client_secrets_file(
            str(self.client_secrets_path), scopes=[CALENDAR_SCOPE], redirect_uri=self.redirect_uri
        )
        try:
            flow.fetch_token(code=code)
        except Exception as exc:  # google client exposes several HTTP error types
            raise GoogleCalendarAuthorizationError("Google Calendar authorization failed") from exc
        self._save_credentials(flow.credentials)

    def _service(self) -> Any:
        _request, _credentials, _flow, build = _load_google_modules()
        credentials = self._load_credentials()
        if credentials is None:
            raise GoogleCalendarAuthorizationError("Google Calendar is not authorized")
        return build("calendar", "v3", credentials=credentials, cache_discovery=False)

    @staticmethod
    def _iso(value: datetime) -> str:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()

    def list_events(self, starts_at: datetime, ends_at: datetime) -> list[CalendarEvent]:
        response = self._service().events().list(
            calendarId=self.calendar_id,
            timeMin=self._iso(starts_at),
            timeMax=self._iso(ends_at),
            singleEvents=True,
            orderBy="startTime",
        ).execute()
        result: list[CalendarEvent] = []
        for item in response.get("items", []):
            start = item.get("start", {}).get("dateTime")
            end = item.get("end", {}).get("dateTime")
            if not start or not end:
                continue
            result.append(CalendarEvent(
                starts_at=datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None),
                ends_at=datetime.fromisoformat(end.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None),
                title=str(item.get("summary") or "Google Calendar event"),
            ))
        return result

    def create_event(self, slot: InterviewSlot) -> str:
        body = {
            "summary": slot.title,
            "description": f"Career Assistant interview\nTopic: {slot.topic}",
            "start": {"dateTime": self._iso(slot.starts_at), "timeZone": "UTC"},
            "end": {"dateTime": self._iso(slot.ends_at), "timeZone": "UTC"},
        }
        event = self._service().events().insert(
            calendarId=self.calendar_id, body=body, sendUpdates="all"
        ).execute()
        event_id = event.get("id")
        if not event_id:
            raise GoogleCalendarAuthorizationError("Google Calendar returned no event id")
        return str(event_id)

    def update_event(self, external_event_id: str, slot: InterviewSlot) -> None:
        body = {
            "summary": slot.title,
            "description": f"Career Assistant interview\nTopic: {slot.topic}",
            "start": {"dateTime": self._iso(slot.starts_at), "timeZone": "UTC"},
            "end": {"dateTime": self._iso(slot.ends_at), "timeZone": "UTC"},
        }
        self._service().events().update(
            calendarId=self.calendar_id, eventId=external_event_id, body=body, sendUpdates="all"
        ).execute()

    def delete_event(self, external_event_id: str) -> None:
        self._service().events().delete(
            calendarId=self.calendar_id, eventId=external_event_id, sendUpdates="all"
        ).execute()


def oauth_state(secret: str, username: str) -> str:
    import hashlib
    import hmac

    timestamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(18)
    payload = f"{username}|{timestamp}|{nonce}"
    signature = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}|{signature}"


def validate_oauth_state(secret: str, expected_username: str, state: str) -> bool:
    import hashlib
    import hmac

    try:
        username, timestamp, nonce, signature = state.split("|", 3)
        payload = f"{username}|{timestamp}|{nonce}"
        age = abs(int(time.time()) - int(timestamp))
    except (ValueError, TypeError):
        return False
    expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return username == expected_username and age <= 600 and hmac.compare_digest(signature, expected)
