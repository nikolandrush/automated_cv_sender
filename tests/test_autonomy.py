from types import SimpleNamespace

from app import autonomy as autonomy_module
from app.autonomy import ActionPolicy, AgentOrchestrator
from app.db import SessionLocal
from app.models import Application, Company, Vacancy, VacancyPosting
from app.sources.base import ParsedPosting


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


def test_resolve_placeholder_company_uses_the_public_job_page_name(monkeypatch) -> None:
    """A Djinni RSS item with no employer name should pick up the real one.

    Without this, a role already known under its real company (e.g. from DOU)
    got re-ingested as a second Vacancy under "Unknown company", because
    ingest_posting dedupes on (company, normalized title) and the two never
    collide.
    """
    db = SessionLocal()
    orchestrator = AgentOrchestrator(db)
    parsed = ParsedPosting(
        platform="djinni",
        company_name="Unknown company",
        role_title="Quality Engineering Manager",
        posting_url="https://djinni.co/jobs/862771-quality-engineering-manager/",
    )
    monkeypatch.setattr(
        autonomy_module,
        "fetch_job_details",
        lambda url: SimpleNamespace(company_name="JustMarkets Tech", location=None, work_format=None),
    )
    try:
        resolved = orchestrator._resolve_placeholder_company(parsed)
        assert resolved.company_name == "JustMarkets Tech"
        assert resolved.role_title == parsed.role_title
    finally:
        db.close()


def test_resolve_placeholder_company_leaves_a_real_name_alone(monkeypatch) -> None:
    db = SessionLocal()
    orchestrator = AgentOrchestrator(db)
    parsed = ParsedPosting(platform="djinni", company_name="Acme", role_title="AI Engineer", posting_url="https://djinni.co/jobs/1/")

    def _unexpected_call(url: str) -> None:
        raise AssertionError("fetch_job_details should not run when the company is already known")

    monkeypatch.setattr(autonomy_module, "fetch_job_details", _unexpected_call)
    try:
        assert orchestrator._resolve_placeholder_company(parsed) is parsed
    finally:
        db.close()


def test_resolve_placeholder_company_skips_non_djinni_platforms() -> None:
    db = SessionLocal()
    orchestrator = AgentOrchestrator(db)
    parsed = ParsedPosting(platform="dou", company_name="Unknown company", role_title="AI Engineer", posting_url="https://jobs.dou.ua/vacancies/1/")
    try:
        assert orchestrator._resolve_placeholder_company(parsed) is parsed
    finally:
        db.close()


def test_prepare_application_allows_a_second_platform_for_the_same_vacancy() -> None:
    """The same vacancy cross-posted on Djinni and Work at a Startup should get

    a separate application attempt on each platform, to raise the odds of
    being noticed, instead of being treated as already handled.
    """
    db = SessionLocal()
    try:
        company = Company(name="Multiplatform Co", normalized_name="multiplatform co test")
        db.add(company)
        db.flush()
        vacancy = Vacancy(company_id=company.id, role_title="Multiplatform Engineer", normalized_role_title="multiplatform engineer test")
        db.add(vacancy)
        db.flush()
        djinni_posting = VacancyPosting(vacancy_id=vacancy.id, platform="djinni", external_job_id="mp-djinni", posting_url="https://djinni.co/jobs/mp/")
        was_posting = VacancyPosting(vacancy_id=vacancy.id, platform="workatastartup", external_job_id="mp-was", posting_url="https://workatastartup.com/jobs/mp/")
        db.add_all([djinni_posting, was_posting])
        db.flush()
        db.add(Application(vacancy_id=vacancy.id, posting_id=djinni_posting.id, submission_platform="djinni", status="submitted"))
        db.flush()

        orchestrator = AgentOrchestrator(db)
        # A second posting on djinni for the very same vacancy is still a repost
        # on the same platform, and stays blocked as already applied.
        repost = VacancyPosting(vacancy_id=vacancy.id, platform="djinni", external_job_id="mp-djinni-2", posting_url="https://djinni.co/jobs/mp-2/")
        db.add(repost)
        db.flush()
        assert orchestrator._prepare_application(repost, vacancy, notify=False) == "already_applied"
        # But a different platform (Work at a Startup) is not blocked by the
        # existing Djinni application for the same vacancy.
        assert orchestrator._prepare_application(was_posting, vacancy, notify=False) != "already_applied"
    finally:
        db.rollback()
        db.close()
