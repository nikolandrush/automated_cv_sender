import asyncio

import pytest

from app.models import ApplicationStatusHistory, Notification
from app.sources.workatastartup_browser import WorkAtStartupApplicationQuestions
from app.workatastartup_submission import submit_ready_applications


class _FakeVacancy:
    role_title = "Test AI Engineer"


class _FakeApplication:
    def __init__(self, application_id: int) -> None:
        self.id = application_id
        self.status = "ready_for_submission"
        self.submission_platform = "workatastartup"
        self.submission_url = f"https://www.workatastartup.com/jobs/{application_id}"
        self.vacancy = _FakeVacancy()
        self.notes = None
        self.cover_letter = "I have practical experience with RAG and LangGraph."
        self.submission_reference = None
        self.submission_confirmed_at = None
        self.submitted_at = None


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


def test_unanswerable_apply_questions_are_surfaced_and_do_not_block_other_applications(tmp_path, monkeypatch) -> None:
    from app import workatastartup_submission as module

    monkeypatch.setattr(module.settings, "autonomous_auto_submit", True)
    monkeypatch.setattr(module.settings, "workatastartup_browser_enabled", True)
    monkeypatch.setattr(module.settings, "answer_bank_path", str(tmp_path / "answer_bank.yaml"))

    first = _FakeApplication(201)
    second = _FakeApplication(202)
    session = _FakeSession([first, second])

    async def fake_submit_one(_db: object, application: _FakeApplication) -> dict[str, object]:
        if application.id == 201:
            raise WorkAtStartupApplicationQuestions(
                ["Describe the most complex system you designed (not just worked on)."]
            )
        return {"status": "submitted", "reference": "https://www.workatastartup.com/jobs/202"}

    monkeypatch.setattr(module, "submit_one", fake_submit_one)

    result = asyncio.run(submit_ready_applications(session))

    assert result == {"attempted": 2, "submitted": 1, "blocked": 1}
    assert first.status == "needs_attention"
    assert second.status == "submitted"
    assert second.submission_reference == "https://www.workatastartup.com/jobs/202"
    assert any(isinstance(item, ApplicationStatusHistory) and item.application_id == 201 for item in session.added)
    assert any(isinstance(item, Notification) and item.application_id == 201 for item in session.added)


def test_submission_disabled_returns_without_attempting(monkeypatch) -> None:
    from app import workatastartup_submission as module

    monkeypatch.setattr(module.settings, "autonomous_auto_submit", False)
    session = _FakeSession([_FakeApplication(203)])

    async def fail_submit_one(*_args: object, **_kwargs: object) -> dict[str, object]:
        raise AssertionError("submit_one must not be called when submission is disabled")

    monkeypatch.setattr(module, "submit_one", fail_submit_one)

    result = asyncio.run(submit_ready_applications(session))
    assert result == {"attempted": 0, "submitted": 0, "blocked": 0}
