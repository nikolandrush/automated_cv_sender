import asyncio
import json

import httpx

from app.main import app
from app.normalization import normalize_text


async def request(method: str, url: str, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
        if url != "/api/health" and not url.startswith("/api/auth/"):
            login = await client.post("/api/auth/login", json={"username": "test-user", "password": "test-password"})
            assert login.status_code == 200, login.text
        return await client.request(method, url, **kwargs)


def test_health() -> None:
    assert asyncio.run(request("GET", "/api/health")).json() == {"status": "ok"}


def test_normalize_text() -> None:
    assert normalize_text(" Senior AI/ML Engineer ") == "senior ai ml engineer"
    assert normalize_text("AI & ML Engineer") == "ai and ml engineer"


def test_company_vacancy_posting_application_flow() -> None:
    async def flow():
        company = (await request("POST", "/api/companies", json={"name": "Acme AI", "aliases": ["ACME"]})).json()
        vacancy = (await request("POST", "/api/vacancies", json={"company_id": company["id"], "role_title": "Senior AI/ML Engineer"})).json()
        posting = (await request("POST", "/api/postings", json={"vacancy_id": vacancy["id"], "platform": "linkedin", "posting_url": "https://example.test/job/1"})).json()
        application = (await request("POST", "/api/applications", json={"vacancy_id": vacancy["id"], "posting_id": posting["id"], "status": "ready_for_submission"})).json()
        return company, vacancy, posting, application

    company, vacancy, posting, application = asyncio.run(flow())
    assert application["status"] == "ready_for_submission"
    confirmed_application = asyncio.run(request("POST", f"/api/applications/{application['id']}/confirm-submission", params={"submission_reference": "dou-confirmation-1"}))
    assert confirmed_application.status_code == 200
    assert confirmed_application.json()["status"] == "submitted"
    duplicate = asyncio.run(request("POST", "/api/vacancies", json={"company_id": company["id"], "role_title": "Senior AI/ML Engineer"}))
    assert duplicate.status_code == 409
    related = asyncio.run(request("POST", "/api/vacancies", json={"company_id": company["id"], "role_title": "Senior AI & ML Engineer"}))
    assert related.status_code == 201
    candidates = asyncio.run(request("GET", f"/api/vacancies/{vacancy['id']}/merge-candidates"))
    assert any(item["vacancy_id"] == related.json()["id"] for item in candidates.json())

    repeated = asyncio.run(request("POST", "/api/applications", json={"vacancy_id": vacancy["id"], "posting_id": posting["id"], "status": "ready_for_submission"}))
    assert repeated.status_code == 409
    explicit_duplicate = asyncio.run(request("POST", "/api/applications", json={"vacancy_id": vacancy["id"], "posting_id": posting["id"], "status": "ready_for_submission", "allow_duplicate": True}))
    assert explicit_duplicate.status_code == 201

    payload = {"platform": "dou", "company_name": "Acme AI", "role_title": "Senior AI ML Engineer II", "posting_url": "https://source.test/job/2", "external_job_id": "2"}
    ingested = asyncio.run(request("POST", "/api/ingest/posting", json={"source_url": payload["posting_url"], "payload": json.dumps(payload)}))
    assert ingested.status_code == 201
    assert ingested.json()["match_type"] == "fuzzy_candidate"
    assert ingested.json()["vacancy"] is None
    fuzzy_posting = ingested.json()["posting"]
    assert fuzzy_posting["status"] == "pending_review"
    assert fuzzy_posting["suggested_vacancy_id"] == vacancy["id"]

    fuzzy_repeat = asyncio.run(request("POST", "/api/ingest/posting", json={"source_url": payload["posting_url"] + "?utm_medium=repeat", "payload": json.dumps(payload)}))
    assert fuzzy_repeat.json()["match_type"] == "existing"
    assert fuzzy_repeat.json()["posting"]["id"] == fuzzy_posting["id"]
    confirmed = asyncio.run(request("POST", f"/api/postings/{fuzzy_posting['id']}/confirm"))
    assert confirmed.json()["vacancy_id"] == vacancy["id"]

    resume = asyncio.run(request("POST", "/api/resume-profiles", json={"slug": "test-ai", "name": "Test AI CV", "target_titles": ["Applied AI Engineer"], "markdown_content": "Python, PostgreSQL and FastAPI"}))
    assert resume.status_code == 201
    fact = asyncio.run(request("POST", "/api/candidate-facts", json={"fact": "Python and PostgreSQL experience", "source_document": "FACT_REGISTER.md", "evidence_status": "CODE VERIFIED", "confirmed": True}))
    assert fact.status_code == 201
    generated = asyncio.run(request("POST", f"/api/resume-profiles/{resume.json()['id']}/generate", json={"vacancy_id": vacancy["id"], "provider": "evidence_adapted"}))
    assert generated.status_code == 201
    assert generated.json()["version_number"] == 1
    assert "unsupported_claims_added" in generated.json()["gap_analysis"]
