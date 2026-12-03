import pytest

from app.local_model import LocalModelConfigurationError, build_evidence_prompt, validate_local_endpoint


def test_local_model_accepts_only_loopback_endpoints() -> None:
    assert validate_local_endpoint("http://127.0.0.1:11434/") == "http://127.0.0.1:11434"
    with pytest.raises(LocalModelConfigurationError):
        validate_local_endpoint("https://api.example.com")
    with pytest.raises(LocalModelConfigurationError):
        validate_local_endpoint("http://api.example.com")


def test_private_endpoint_requires_explicit_opt_in() -> None:
    with pytest.raises(LocalModelConfigurationError):
        validate_local_endpoint("http://172.31.250.2:11434")
    assert validate_local_endpoint("http://172.31.250.2:11434", allow_private=True) == "http://172.31.250.2:11434"
    with pytest.raises(LocalModelConfigurationError):
        validate_local_endpoint("https://172.31.250.2:11434", allow_private=True)



def test_evidence_prompt_requires_user_for_unknown_facts() -> None:
    prompt = build_evidence_prompt("What is your salary expectation?", ["Confirmed: Python experience"])
    assert "NEEDS_USER_INPUT" in prompt
    assert "Do not invent" in prompt
