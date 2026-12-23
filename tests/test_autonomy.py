from types import SimpleNamespace

from sqlalchemy import text

from app import autonomy as autonomy_module
from app.autonomy import ActionPolicy, AgentOrchestrator
from app.db import SessionLocal
from app.models import Application, Company, Notification, ResumeProfile, Vacancy, VacancyPosting
from app.scoring import VacancyScore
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


def test_prepare_application_drafts_a_close_miss_instead_of_dropping_it(monkeypatch) -> None:
    """A vacancy that matched a RoleProfile and scored well, but is missing one
    required term the candidate has no confirmed evidence for, used to be
    dropped with only a notification and never even got a draft. It is still
    worth a manual-review draft; only auto-submission stays blocked.
    """
    db = SessionLocal()
    try:
        company = Company(name="Close Miss Co", normalized_name="close miss co test")
        db.add(company)
        profile = ResumeProfile(slug="close-miss-cv-test", name="Close Miss CV", markdown_content="#### Project\nSome experience.", status="active")
        db.add(profile)
        db.flush()
        vacancy = Vacancy(company_id=company.id, role_title="Senior AI Engineer", normalized_role_title="senior ai engineer close miss test", description="Looking for a Senior AI Engineer with Kubernetes experience.")
        db.add(vacancy)
        db.flush()
        posting = VacancyPosting(vacancy_id=vacancy.id, platform="djinni", external_job_id="close-miss-1", posting_url="https://djinni.co/jobs/close-miss/")
        db.add(posting)
        db.flush()
        # An earlier cycle already alerted on this vacancy as ineligible,
        # before close-miss drafting existed. Once a real draft is created
        # for it below, this stale alert should stop looking contradictory
        # in the pending notifications list.
        stale_notification = Notification(kind="vacancy_not_eligible", dedupe_key="vacancy_not_eligible:djinni vacancy not eligible: Senior AI Engineer", title="djinni vacancy not eligible: Senior AI Engineer", body="stale")
        db.add(stale_notification)
        db.flush()

        monkeypatch.setattr(
            autonomy_module,
            "score_vacancy",
            lambda *a, **k: VacancyScore(70, False, ["ai"], ["kubernetes"], [], ["AI/ML Engineer"], [], "not eligible for autonomous submission: missing required evidence or professional direction match"),
        )
        monkeypatch.setattr(autonomy_module, "match_vacancy", lambda db, vacancy: {"status": "MATCHED", "selected_resume_profile_id": profile.id, "ranking": []})

        orchestrator = AgentOrchestrator(db)
        outcome = orchestrator._prepare_application(posting, vacancy, notify=False)

        application = db.query(Application).filter(Application.vacancy_id == vacancy.id).one()
        assert application.status == "draft"
        assert outcome == "review_draft"
        assert "auto_submit=False" in (application.notes or "")
        db.refresh(stale_notification)
        assert stale_notification.status == "acknowledged"
        assert stale_notification.application_id == application.id
    finally:
        # _prepare_application commits internally, so a plain rollback here
        # would not undo it; delete everything this test created (in FK
        # order) so a repeat run never collides on the unique company name.
        db.rollback()
        db.execute(text("DELETE FROM notifications WHERE dedupe_key = 'vacancy_not_eligible:djinni vacancy not eligible: Senior AI Engineer'"))
        db.execute(text("DELETE FROM applications WHERE vacancy_id IN (SELECT id FROM vacancies WHERE normalized_role_title = 'senior ai engineer close miss test')"))
        db.execute(text("DELETE FROM resume_versions WHERE vacancy_id IN (SELECT id FROM vacancies WHERE normalized_role_title = 'senior ai engineer close miss test')"))
        db.execute(text("DELETE FROM vacancy_postings WHERE vacancy_id IN (SELECT id FROM vacancies WHERE normalized_role_title = 'senior ai engineer close miss test')"))
        db.execute(text("DELETE FROM vacancies WHERE normalized_role_title = 'senior ai engineer close miss test'"))
        db.execute(text("DELETE FROM resume_profiles WHERE slug = 'close-miss-cv-test'"))
        db.execute(text("DELETE FROM companies WHERE normalized_name = 'close miss co test'"))
        db.commit()
        db.close()


def test_prepare_application_close_miss_falls_back_when_every_cv_is_blocked(monkeypatch) -> None:
    """semantic_matching.py applies the same required-terms hard constraint

    score_vacancy already relaxed into a close_miss draft, so every CV in the
    ranking ends up BLOCKED_HARD_CONSTRAINT for the identical reason (e.g. a
    vacancy asking for Snowflake that none of the five CVs mention). Without
    a fallback this vacancy died a second time right after the score-level
    gate decided it deserved a manual-review draft — exactly what happened to
    a real GreenM vacancy the user had to point out by hand.
    """
    db = SessionLocal()
    try:
        company = Company(name="Blocked CV Co", normalized_name="blocked cv co test")
        db.add(company)
        profile = ResumeProfile(slug="blocked-cv-test", name="Blocked CV", markdown_content="#### Project\nSome experience.", status="active")
        db.add(profile)
        db.flush()
        vacancy = Vacancy(company_id=company.id, role_title="Senior AI Engineer", normalized_role_title="senior ai engineer blocked cv test", description="Looking for a Senior AI Engineer with Snowflake experience.")
        db.add(vacancy)
        db.flush()
        posting = VacancyPosting(vacancy_id=vacancy.id, platform="dou", external_job_id="blocked-cv-1", posting_url="https://jobs.dou.ua/vacancies/blocked-cv/")
        db.add(posting)
        db.flush()

        monkeypatch.setattr(
            autonomy_module,
            "score_vacancy",
            lambda *a, **k: VacancyScore(76, False, ["ai"], ["snowflake"], [], ["AI/ML Engineer"], [], "not eligible for autonomous submission: missing required evidence or professional direction match"),
        )
        monkeypatch.setattr(
            autonomy_module,
            "match_vacancy",
            lambda db, vacancy: {
                "status": "NEEDS_USER_INPUT",
                "reason": "No sufficiently confident eligible CV; user selection or review is required",
                "selected_resume_profile_id": None,
                "ranking": [{"resume_profile_id": profile.id, "resume_profile_name": profile.name, "status": "BLOCKED_HARD_CONSTRAINT", "score": 0.73}],
            },
        )

        orchestrator = AgentOrchestrator(db)
        outcome = orchestrator._prepare_application(posting, vacancy, notify=False)

        application = db.query(Application).filter(Application.vacancy_id == vacancy.id).one()
        assert application.status == "draft"
        assert outcome == "review_draft"
    finally:
        db.rollback()
        db.execute(text("DELETE FROM applications WHERE vacancy_id IN (SELECT id FROM vacancies WHERE normalized_role_title = 'senior ai engineer blocked cv test')"))
        db.execute(text("DELETE FROM resume_versions WHERE vacancy_id IN (SELECT id FROM vacancies WHERE normalized_role_title = 'senior ai engineer blocked cv test')"))
        db.execute(text("DELETE FROM vacancy_postings WHERE vacancy_id IN (SELECT id FROM vacancies WHERE normalized_role_title = 'senior ai engineer blocked cv test')"))
        db.execute(text("DELETE FROM vacancies WHERE normalized_role_title = 'senior ai engineer blocked cv test'"))
        db.execute(text("DELETE FROM resume_profiles WHERE slug = 'blocked-cv-test'"))
        db.execute(text("DELETE FROM companies WHERE normalized_name = 'blocked cv co test'"))
        db.commit()
        db.close()
