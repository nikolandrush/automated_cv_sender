from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import (Application, ApplicationStatusHistory, CandidateFact, Company, JobSource, RoleProfile,
                        ResumeProfile, ResumeVersion, Vacancy, VacancyPosting)
from app.normalization import normalize_text, role_similarity
from app.resume_generator import AdaptedResumeProvider, DraftResumeProvider
from app.ingestion import PostingIdentityConflict, ingest_posting
from app.sources.manual import parse_json_posting
from app.telemetry import configure_telemetry
from app.schemas import (
    ApplicationCreate, ApplicationRead, CompanyCreate, CompanyRead, PostingCreate, PostingRead,
    ApplicationStatusHistoryRead, ApplicationStatusUpdate, CandidateFactCreate, CandidateFactRead, IngestPostingRequest,
    IngestPostingResponse, JobSourceCreate, JobSourceRead, ResumeProfileCreate, ResumeProfileRead, ResumeVersionCreate,
    ResumeGenerateRequest, ResumeVersionRead, RoleProfileCreate, RoleProfileRead, VacancyCreate, VacancyRead,
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
configure_telemetry(app)


@app.post("/api/ingest/posting", response_model=IngestPostingResponse, status_code=201)
async def ingest_posting_endpoint(payload: IngestPostingRequest, db: Session = Depends(get_db)) -> dict[str, object]:
    parsed = parse_json_posting(payload.payload, payload.source_url)
    try:
        vacancy, posting, match_type, warning = ingest_posting(parsed, db)
    except PostingIdentityConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"vacancy": vacancy, "posting": posting, "match_type": match_type, "idempotency_warning": warning}


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/role-profiles", response_model=RoleProfileRead, status_code=201)
async def create_role_profile(payload: RoleProfileCreate, db: Session = Depends(get_db)) -> RoleProfile:
    item = RoleProfile(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/role-profiles", response_model=list[RoleProfileRead])
async def list_role_profiles(db: Session = Depends(get_db)) -> list[RoleProfile]:
    return list(db.scalars(select(RoleProfile).order_by(RoleProfile.priority, RoleProfile.canonical_title)))


@app.post("/api/job-sources", response_model=JobSourceRead, status_code=201)
async def create_job_source(payload: JobSourceCreate, db: Session = Depends(get_db)) -> JobSource:
    item = JobSource(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/job-sources", response_model=list[JobSourceRead])
async def list_job_sources(db: Session = Depends(get_db)) -> list[JobSource]:
    return list(db.scalars(select(JobSource).order_by(JobSource.priority, JobSource.name)))


@app.post("/api/resume-profiles", response_model=ResumeProfileRead, status_code=201)
async def create_resume_profile(payload: ResumeProfileCreate, db: Session = Depends(get_db)) -> ResumeProfile:
    item = ResumeProfile(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/resume-profiles", response_model=list[ResumeProfileRead])
async def list_resume_profiles(db: Session = Depends(get_db)) -> list[ResumeProfile]:
    return list(db.scalars(select(ResumeProfile).order_by(ResumeProfile.name)))


@app.post("/api/resume-versions", response_model=ResumeVersionRead, status_code=201)
async def create_resume_version(payload: ResumeVersionCreate, db: Session = Depends(get_db)) -> ResumeVersion:
    if db.get(ResumeProfile, payload.resume_profile_id) is None:
        raise HTTPException(404, "Resume profile not found")
    if payload.vacancy_id is not None and db.get(Vacancy, payload.vacancy_id) is None:
        raise HTTPException(404, "Vacancy not found")
    latest = db.scalar(select(func.max(ResumeVersion.version_number)).where(ResumeVersion.resume_profile_id == payload.resume_profile_id)) or 0
    item = ResumeVersion(**payload.model_dump(), version_number=latest + 1)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/resume-profiles/{profile_id}/versions", response_model=list[ResumeVersionRead])
async def list_resume_versions(profile_id: int, db: Session = Depends(get_db)) -> list[ResumeVersion]:
    if db.get(ResumeProfile, profile_id) is None:
        raise HTTPException(404, "Resume profile not found")
    return list(db.scalars(select(ResumeVersion).where(ResumeVersion.resume_profile_id == profile_id).order_by(ResumeVersion.version_number.desc())))


@app.post("/api/resume-profiles/{profile_id}/generate", response_model=ResumeVersionRead, status_code=201)
async def generate_resume_version(profile_id: int, payload: ResumeGenerateRequest, db: Session = Depends(get_db)) -> ResumeVersion:
    profile = db.get(ResumeProfile, profile_id)
    if profile is None:
        raise HTTPException(404, "Resume profile not found")
    vacancy = db.get(Vacancy, payload.vacancy_id) if payload.vacancy_id is not None else None
    if payload.vacancy_id is not None and vacancy is None:
        raise HTTPException(404, "Vacancy not found")
    facts = list(db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
    if payload.provider not in {"draft_copy", "evidence_adapted"}:
        raise HTTPException(422, "Unsupported resume provider")
    provider = DraftResumeProvider() if payload.provider == "draft_copy" else AdaptedResumeProvider()
    result = provider.generate(profile, vacancy, facts)
    latest = db.scalar(select(func.max(ResumeVersion.version_number)).where(ResumeVersion.resume_profile_id == profile_id)) or 0
    version = ResumeVersion(resume_profile_id=profile_id, vacancy_id=payload.vacancy_id, version_number=latest + 1, content=result.content, generation_method=result.generation_method, gap_analysis=result.gap_analysis, used_fact_ids=result.used_fact_ids)
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


@app.post("/api/candidate-facts", response_model=CandidateFactRead, status_code=201)
async def create_candidate_fact(payload: CandidateFactCreate, db: Session = Depends(get_db)) -> CandidateFact:
    item = CandidateFact(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/candidate-facts", response_model=list[CandidateFactRead])
async def list_candidate_facts(db: Session = Depends(get_db)) -> list[CandidateFact]:
    return list(db.scalars(select(CandidateFact).order_by(CandidateFact.id)))


@app.post("/api/companies", response_model=CompanyRead, status_code=201)
async def create_company(payload: CompanyCreate, db: Session = Depends(get_db)) -> Company:
    company = Company(name=payload.name, normalized_name=normalize_text(payload.name), aliases=", ".join(payload.aliases) or None, website=payload.website)
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


@app.get("/api/companies", response_model=list[CompanyRead])
async def list_companies(db: Session = Depends(get_db)) -> list[Company]:
    return list(db.scalars(select(Company).order_by(Company.name)))


@app.post("/api/vacancies", response_model=VacancyRead, status_code=201)
async def create_vacancy(payload: VacancyCreate, db: Session = Depends(get_db)) -> Vacancy:
    if db.get(Company, payload.company_id) is None:
        raise HTTPException(404, "Company not found")
    vacancy = Vacancy(**payload.model_dump(), normalized_role_title=normalize_text(payload.role_title))
    db.add(vacancy)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "A vacancy with the same company and role already exists") from exc
    db.refresh(vacancy)
    return vacancy


@app.get("/api/vacancies", response_model=list[VacancyRead])
async def list_vacancies(db: Session = Depends(get_db)) -> list[Vacancy]:
    return list(db.scalars(select(Vacancy).order_by(Vacancy.created_at.desc())))


@app.get("/api/vacancies/{vacancy_id}/merge-candidates")
async def merge_candidates(vacancy_id: int, threshold: float = 0.88, db: Session = Depends(get_db)) -> list[dict[str, object]]:
    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(404, "Vacancy not found")
    candidates = []
    for other in db.scalars(select(Vacancy).where(Vacancy.company_id == vacancy.company_id, Vacancy.id != vacancy.id)):
        score = role_similarity(vacancy.role_title, other.role_title)
        if score >= threshold:
            candidates.append({"vacancy_id": other.id, "role_title": other.role_title, "similarity": round(score, 4)})
    return sorted(candidates, key=lambda item: item["similarity"], reverse=True)


@app.post("/api/postings", response_model=PostingRead, status_code=201)
async def create_posting(payload: PostingCreate, db: Session = Depends(get_db)) -> VacancyPosting:
    if db.get(Vacancy, payload.vacancy_id) is None:
        raise HTTPException(404, "Vacancy not found")
    posting = VacancyPosting(**payload.model_dump())
    db.add(posting)
    db.commit()
    db.refresh(posting)
    return posting


@app.post("/api/applications", response_model=ApplicationRead, status_code=201)
async def create_application(payload: ApplicationCreate, db: Session = Depends(get_db)) -> Application:
    if db.get(Vacancy, payload.vacancy_id) is None:
        raise HTTPException(404, "Vacancy not found")
    if payload.posting_id is not None and db.get(VacancyPosting, payload.posting_id) is None:
        raise HTTPException(404, "Posting not found")
    if payload.posting_id is not None:
        existing = db.scalar(select(Application).where(Application.posting_id == payload.posting_id, Application.status != "withdrawn"))
        if existing is not None and not payload.allow_duplicate:
            raise HTTPException(409, "An active application already exists for this posting")
    application_data = payload.model_dump(exclude={"allow_duplicate"})
    application = Application(**application_data)
    db.add(application)
    db.commit()
    db.refresh(application)
    db.add(ApplicationStatusHistory(application_id=application.id, from_status=None, to_status=application.status, note="Application created"))
    db.commit()
    return application


@app.post("/api/postings/{posting_id}/confirm", response_model=PostingRead)
async def confirm_posting(posting_id: int, db: Session = Depends(get_db)) -> VacancyPosting:
    posting = db.get(VacancyPosting, posting_id)
    if posting is None:
        raise HTTPException(404, "Posting not found")
    if posting.status != "pending_review" or posting.suggested_vacancy_id is None:
        raise HTTPException(422, "Posting has no pending fuzzy suggestion")
    posting.vacancy_id = posting.suggested_vacancy_id
    posting.status = "confirmed"
    db.commit()
    db.refresh(posting)
    return posting


@app.patch("/api/applications/{application_id}/status", response_model=ApplicationRead)
async def update_application_status(application_id: int, payload: ApplicationStatusUpdate, db: Session = Depends(get_db)) -> Application:
    allowed = {"draft", "submitted", "follow_up", "interview", "offer", "rejected", "withdrawn"}
    if payload.status not in allowed:
        raise HTTPException(422, "Unsupported application status")
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    previous = application.status
    if previous == payload.status:
        return application
    application.status = payload.status
    db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status=payload.status, note=payload.note))
    db.commit()
    db.refresh(application)
    return application


@app.get("/api/applications/{application_id}/status-history", response_model=list[ApplicationStatusHistoryRead])
async def application_status_history(application_id: int, db: Session = Depends(get_db)) -> list[ApplicationStatusHistory]:
    if db.get(Application, application_id) is None:
        raise HTTPException(404, "Application not found")
    return list(db.scalars(select(ApplicationStatusHistory).where(ApplicationStatusHistory.application_id == application_id).order_by(ApplicationStatusHistory.changed_at)))


@app.post("/api/vacancies/{target_id}/merge/{source_id}", response_model=VacancyRead)
async def merge_vacancies(target_id: int, source_id: int, db: Session = Depends(get_db)) -> Vacancy:
    target = db.get(Vacancy, target_id)
    source = db.get(Vacancy, source_id)
    if target is None or source is None:
        raise HTTPException(404, "Vacancy not found")
    if target.id == source.id or target.company_id != source.company_id:
        raise HTTPException(422, "Only vacancies from the same company can be merged")
    for posting in source.postings:
        posting.vacancy_id = target.id
    for application in source.applications:
        application.vacancy_id = target.id
    db.delete(source)
    db.commit()
    db.refresh(target)
    return target


@app.get("/api/vacancies/{vacancy_id}/applications", response_model=list[ApplicationRead])
async def list_applications(vacancy_id: int, db: Session = Depends(get_db)) -> list[Application]:
    if db.get(Vacancy, vacancy_id) is None:
        raise HTTPException(404, "Vacancy not found")
    return list(db.scalars(select(Application).where(Application.vacancy_id == vacancy_id).order_by(Application.created_at)))

