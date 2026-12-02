import httpx
import pytest

from app.sources.djinni import DjinniSubmitAdapter, DjinniSubmissionError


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
