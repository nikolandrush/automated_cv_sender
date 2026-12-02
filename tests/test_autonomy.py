from types import SimpleNamespace

from app.autonomy import ActionPolicy


def test_policy_blocks_submission_without_real_adapter() -> None:
    application = SimpleNamespace(status="draft", submission_url="https://example.test/apply")
    decision = ActionPolicy(auto_submit=True).submit_application(application, submit_adapter_available=False)
    assert not decision.allowed
    assert "adapter" in decision.reason


def test_policy_blocks_duplicate_submission() -> None:
    application = SimpleNamespace(status="submitted", submission_url="https://example.test/apply")
    decision = ActionPolicy(auto_submit=True).submit_application(application, submit_adapter_available=True)
    assert not decision.allowed
    assert "duplicate" in decision.reason


def test_policy_allows_only_verified_draft_channel() -> None:
    application = SimpleNamespace(status="draft", submission_url="https://example.test/apply")
    decision = ActionPolicy(auto_submit=True).submit_application(application, submit_adapter_available=True)
    assert decision.allowed
