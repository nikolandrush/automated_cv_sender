import httpx
import pytest

from app.djinni_submission import submit_ready_applications
from app.models import ApplicationStatusHistory, Notification
from app.sources.djinni import DjinniSubmitAdapter, DjinniSubmissionError
from app.sources.djinni_browser import DjinniRecruiterQuestions


class _FakeVacancy:
    role_title = "Test ML Engineer"


class _FakeApplication:
    def __init__(self, application_id: int) -> None:
        self.id = application_id
        self.status = "ready_for_submission"
        self.submission_platform = "djinni"
        self.submission_url = f"https://djinni.co/jobs/{application_id}-test/"
        self.vacancy = _FakeVacancy()
        self.notes = None


class _FakeSession:
    def __init__(self, applications: list[_FakeApplication]) -> None:
        self.applications = applications
        self.added: list[object] = []
        self.rolled_back = False

    def scalars(self, _statement: object) -> list[_FakeApplication]:
        return list(self.applications)

    def scalar(self, _statement: object) -> None:
        return None

    def add(self, item: object) -> None:
        self.added.append(item)

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        self.rolled_back = True


def test_djinni_submit_requires_explicit_confirmation() -> None:
    with pytest.raises(DjinniSubmissionError, match="confirmation"):
        DjinniSubmitAdapter().submit(
            "https://djinni.co/jobs/860749-test/",
            csrf_token="token",
            answers={"answer_1": "answer"},
            message="message",
            email="candidate@example.com",
            client=httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, text="unused"))),
        )


def test_djinni_submit_accepts_only_verifiable_confirmation() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, text="Application sent", request=request))
    with httpx.Client(transport=transport) as client:
        result = DjinniSubmitAdapter().submit(
            "https://djinni.co/jobs/860749-test/",
            csrf_token="token",
            answers={"answer_1": "answer"},
            message="message",
            email="candidate@example.com",
            client=client,
            user_confirmed=True,
        )

    assert result.status == "submitted"
    assert result.confirmation_url == "https://djinni.co/jobs/860749-test/"


def test_recruiter_questions_are_surfaced_and_do_not_block_other_applications(tmp_path, monkeypatch) -> None:
    import asyncio

    from app import djinni_submission as module

    monkeypatch.setattr(module.settings, "autonomous_auto_submit", True)
    monkeypatch.setattr(module.settings, "djinni_browser_enabled", True)
    monkeypatch.setattr(module.settings, "answer_bank_path", str(tmp_path / "answer_bank.yaml"))

    first = _FakeApplication(101)
    second = _FakeApplication(102)
    session = _FakeSession([first, second])

    async def fake_submit_one(_db: object, application: _FakeApplication) -> dict[str, object]:
        if application.id == 101:
            raise DjinniRecruiterQuestions(["How many years of commercial ML experience?"])
        return {"status": "submitted", "reference": "https://djinni.co/jobs/102-test/?applied=ok"}

    monkeypatch.setattr(module, "submit_one", fake_submit_one)

    result = asyncio.run(submit_ready_applications(session))

    assert result == {"attempted": 2, "submitted": 1, "blocked": 1}
    assert first.status == "needs_attention"
    assert second.status == "submitted"
    assert second.submission_reference == "https://djinni.co/jobs/102-test/?applied=ok"
    assert any(isinstance(item, ApplicationStatusHistory) and item.application_id == 101 for item in session.added)
    assert any(isinstance(item, Notification) and item.application_id == 101 for item in session.added)
