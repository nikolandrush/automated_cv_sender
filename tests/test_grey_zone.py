from sqlalchemy import delete

from app.db import SessionLocal
from app.grey_zone import (
    GreyZoneEntry,
    active_grey_zone_entries,
    backfill_application_confidence,
    build_grey_zone_digest,
    parse_confidence,
)
from app.models import Application, Company, ResumeProfile, SemanticMatch, Vacancy


def test_parse_confidence_reads_appended_notes() -> None:
    assert parse_confidence("Prepared automatically; score=70; match_confidence=0.631") == 0.631
    assert parse_confidence("match_confidence=0.556") == 0.556
    assert parse_confidence("Prepared automatically; score=70") is None


def test_digest_lists_entries_with_confidence_and_link() -> None:
    entries = [
        GreyZoneEntry(
            application_id=17,
            status="draft",
            title="Data Engineer",
            company="Acme",
            confidence=0.556,
            score=76,
            url="https://djinni.co/jobs/1337/",
        )
    ]
    text = build_grey_zone_digest(entries)
    assert "серой зоне 0.50–0.79" in text
    assert "#17 · Data Engineer · Acme" in text
    assert "confidence 55.6%" in text
    assert "https://djinni.co/jobs/1337/" in text


def test_backfill_uses_persisted_semantic_match_and_digest_can_find_it() -> None:
    db = SessionLocal()
    company = Company(name="Grey Zone Test Co", normalized_name="grey zone test co")
    vacancy_id = profile_id = application_id = None
    try:
        db.add(company)
        db.flush()
        vacancy = Vacancy(company_id=company.id, role_title="Grey Zone Test Role", normalized_role_title="grey zone test role", status="open")
        profile = ResumeProfile(slug="grey-zone-test-profile", name="Grey Zone CV", target_titles=[], markdown_content="Python", status="active")
        db.add_all([vacancy, profile])
        db.flush()
        vacancy_id, profile_id = vacancy.id, profile.id
        db.add(
            SemanticMatch(
                vacancy_id=vacancy_id,
                resume_profile_id=profile_id,
                model_name="test",
                model_version="1",
                dimension=3,
                status="ELIGIBLE",
                score=0.631,
                components={},
                explanation={},
            )
        )
        application = Application(
            vacancy_id=vacancy_id,
            status="draft",
            submission_platform="djinni",
            submission_url="https://djinni.co/jobs/999/",
            notes="Prepared automatically; score=70",
        )
        db.add(application)
        db.commit()
        application_id = application.id

        result = backfill_application_confidence(db)
        db.refresh(application)
        assert result["confidence_backfilled"] >= 1
        assert parse_confidence(application.notes) == 0.631

        entries = active_grey_zone_entries(db)
        assert any(entry.application_id == application.id for entry in entries)
    finally:
        db.rollback()
        if application_id is not None:
            db.execute(delete(Application).where(Application.id == application_id))
        if vacancy_id is not None:
            db.execute(delete(SemanticMatch).where(SemanticMatch.vacancy_id == vacancy_id))
            db.execute(delete(Vacancy).where(Vacancy.id == vacancy_id))
        if profile_id is not None:
            db.execute(delete(ResumeProfile).where(ResumeProfile.id == profile_id))
        db.execute(delete(Company).where(Company.id == company.id))
        db.commit()
        db.close()
