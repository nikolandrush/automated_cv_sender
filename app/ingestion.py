from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Company, Vacancy, VacancyPosting
from app.normalization import normalize_posting_url, normalize_text, role_similarity, roles_compatible


# Djinni's RSS feed omits the employer name for many items. Treating all of
# them as one company caused unrelated roles to be fuzzy-matched together.
PLACEHOLDER_COMPANIES = {"unknown company", "unknown", "n a", "na"}
from app.sources.base import ParsedPosting


class PostingIdentityConflict(Exception):
    pass


def _find_existing_posting(parsed: ParsedPosting, normalized_url: str | None, db: Session) -> VacancyPosting | None:
    if parsed.external_job_id:
        return db.scalar(select(VacancyPosting).where(VacancyPosting.platform == parsed.platform, VacancyPosting.external_job_id == parsed.external_job_id))
    if normalized_url:
        return db.scalar(select(VacancyPosting).where(VacancyPosting.platform == parsed.platform, VacancyPosting.normalized_posting_url == normalized_url))
    return None


def ingest_posting(parsed: ParsedPosting, db: Session) -> tuple[Vacancy | None, VacancyPosting, str, str | None]:
    normalized_url = normalize_posting_url(parsed.posting_url)
    existing = _find_existing_posting(parsed, normalized_url, db)
    if existing is not None:
        linked = existing.vacancy
        existing_company = normalize_text(existing.source_company_name) if existing.source_company_name else (linked.company.normalized_name if linked is not None else None)
        existing_role = normalize_text(existing.source_role_title) if existing.source_role_title else (linked.normalized_role_title if linked is not None else None)
        if existing_company != normalize_text(parsed.company_name) or existing_role != normalize_text(parsed.role_title):
            raise PostingIdentityConflict("Source identity matches an existing posting, but company or role changed; existing link was preserved")
        return linked, existing, "existing", None

    company_name = normalize_text(parsed.company_name)
    company = db.scalar(select(Company).where(Company.normalized_name == company_name))
    if company is None:
        try:
            with db.begin_nested():
                company = Company(name=parsed.company_name, normalized_name=company_name)
                db.add(company)
                db.flush()
        except IntegrityError:
            company = db.scalar(select(Company).where(Company.normalized_name == company_name))
            if company is None:
                raise

    normalized_role = normalize_text(parsed.role_title)
    vacancy = db.scalar(select(Vacancy).where(Vacancy.company_id == company.id, Vacancy.normalized_role_title == normalized_role))
    match_type = "exact"
    status = "confirmed"
    suggested_vacancy_id = None
    similarity_score = None
    if vacancy is None:
        possible = list(db.scalars(select(Vacancy).where(Vacancy.company_id == company.id)))
        ranked = sorted(((role_similarity(parsed.role_title, item.role_title), item) for item in possible), reverse=True, key=lambda pair: pair[0])
        fuzzy_allowed = company_name not in PLACEHOLDER_COMPANIES
        if (
            fuzzy_allowed
            and ranked
            and ranked[0][0] >= 0.88
            and roles_compatible(parsed.role_title, ranked[0][1].role_title)
        ):
            vacancy = None
            suggested_vacancy_id = ranked[0][1].id
            similarity_score = ranked[0][0]
            match_type = "fuzzy_candidate"
            status = "pending_review"
        else:
            try:
                with db.begin_nested():
                    vacancy = Vacancy(company_id=company.id, role_title=parsed.role_title, normalized_role_title=normalized_role, description=parsed.description, location=parsed.location, work_format=parsed.work_format)
                    db.add(vacancy)
                    db.flush()
            except IntegrityError:
                vacancy = db.scalar(select(Vacancy).where(Vacancy.company_id == company.id, Vacancy.normalized_role_title == normalized_role))
                if vacancy is None:
                    raise
            match_type = "new"

    posting = VacancyPosting(vacancy_id=vacancy.id if vacancy is not None else None, suggested_vacancy_id=suggested_vacancy_id, platform=parsed.platform, external_job_id=parsed.external_job_id, posting_url=parsed.posting_url, normalized_posting_url=normalized_url, application_url=parsed.application_url, raw_title=parsed.raw_title, source_company_name=parsed.company_name, source_role_title=parsed.role_title, status=status, similarity_score=similarity_score)
    db.add(posting)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _find_existing_posting(parsed, normalized_url, db)
        if existing is None:
            raise
        linked = existing.vacancy
        existing_company = normalize_text(existing.source_company_name) if existing.source_company_name else (linked.company.normalized_name if linked is not None else None)
        existing_role = normalize_text(existing.source_role_title) if existing.source_role_title else (linked.normalized_role_title if linked is not None else None)
        if existing_company != normalize_text(parsed.company_name) or existing_role != normalize_text(parsed.role_title):
            raise PostingIdentityConflict("Source identity matches an existing posting, but company or role changed; existing link was preserved")
        return linked, existing, "existing", None
    if vacancy is not None:
        db.refresh(vacancy)
    db.refresh(posting)
    warning = None if parsed.external_job_id or normalized_url else "No external_job_id or posting URL supplied; idempotency is not guaranteed"
    return vacancy, posting, match_type, warning
