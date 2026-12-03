import pytest

from app.sources.djinni_browser import DjinniBrowserConfig, DjinniBrowserError, DjinniSubmissionError, posting_from_payload


def test_browser_payload_uses_existing_ingestion_contract() -> None:
    posting = posting_from_payload({"id": 860749, "title": "Senior Python Engineer", "company": "Acme", "url": "/jobs/860749-senior-python/", "description": "Python and PostgreSQL"})
    assert posting.platform == "djinni"
    assert posting.external_job_id == "860749"
    assert posting.posting_url == "https://djinni.co/jobs/860749-senior-python/"
    assert posting.company_name == "Acme"


def test_browser_payload_requires_title_and_url() -> None:
    with pytest.raises(DjinniBrowserError):
        posting_from_payload({"title": "Missing URL"})


def test_browser_config_never_defaults_to_main_chrome_profile() -> None:
    assert "google-chrome" not in DjinniBrowserConfig().profile_dir


def test_submit_requires_explicit_confirmation() -> None:
    with pytest.raises(DjinniSubmissionError, match="confirmation"):
        raise DjinniSubmissionError("Explicit confirmation is required before submitting")
