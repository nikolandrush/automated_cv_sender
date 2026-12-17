import asyncio
import hmac
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.calendar_planner import CalendarEvent, InterviewSlot, PlannerSettings, evaluate_slot
from app.google_calendar import GoogleCalendarAuthorizationError, GoogleCalendarConfigurationError, GoogleCalendarProvider, oauth_state, validate_oauth_state
from app.djinni_submission import submit_ready_applications, submit_single_application
from app.sources.djinni_browser import DjinniBrowserError
from app.benchmark import load_embedding_benchmark
from app.db import SessionLocal, get_db
from app.models import (AgentRun, Application, ApplicationStatusHistory, CandidateFact, Company, JobSource, Notification,
                        RoleProfile, SearchProfile, ResumeProfile, ResumeVersion, Vacancy, VacancyPosting, Interview, SemanticMatch)
from app.scoring import score_vacancy
from app.autonomy import AgentOrchestrator
from app.scheduler import autonomous_loop, djinni_chat_loop, hourly_report_loop, telegram_updates_loop, workatastartup_backfill_loop, workatastartup_chat_loop
from app.telegram import telegram_configured
from app.normalization import normalize_text, role_similarity
from app.resume_generator import AdaptedResumeProvider, DraftResumeProvider
from app.ingestion import PostingIdentityConflict, ingest_posting
from app.local_model import OllamaProvider, build_evidence_prompt
from app.semantic_matching import match_vacancy
from app.sources.manual import parse_json_posting
from app.sources.djinni_browser import DjinniBrowserAdapter, DjinniBrowserConfig
from app.telemetry import configure_telemetry
from app.verification import router as verification_router
from app.auth import SESSION_TTL_SECONDS, LoginThrottle, create_session, read_session, verify_password
from app.schemas import (
    ApplicationCreate, ApplicationRead, CompanyCreate, CompanyRead, PostingCreate, PostingRead,
    ApplicationStatusHistoryRead, ApplicationStatusUpdate, CandidateFactCreate, CandidateFactRead, IngestPostingRequest,
    IngestPostingResponse, JobSourceCreate, JobSourceRead, ResumeProfileCreate, ResumeProfileRead, ResumeVersionCreate,
    InterviewCreate, InterviewRead, ResumeGenerateRequest, ResumeVersionRead, RoleProfileCreate, RoleProfileRead, SearchProfileCreate, SearchProfileRead, VacancyCreate, VacancyRead,
    LocalAnswerRequest, CalendarActionRequest,
)

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    stop_event = asyncio.Event()
    task = asyncio.create_task(autonomous_loop(stop_event)) if settings.autonomous_agent_enabled else None
    report_task = asyncio.create_task(hourly_report_loop(stop_event)) if settings.autonomous_agent_enabled and settings.telegram_hourly_report_enabled else None
    chat_task = asyncio.create_task(djinni_chat_loop(stop_event)) if settings.djinni_browser_enabled and settings.djinni_chat_monitor_enabled else None
    was_chat_task = asyncio.create_task(workatastartup_chat_loop(stop_event)) if settings.workatastartup_browser_enabled and settings.workatastartup_chat_monitor_enabled else None
    was_backfill_task = asyncio.create_task(workatastartup_backfill_loop(stop_event)) if settings.workatastartup_browser_enabled and settings.workatastartup_backfill_enabled else None
    telegram_updates_task = asyncio.create_task(telegram_updates_loop(stop_event)) if telegram_configured() else None
    try:
        yield
    finally:
        if task is not None or report_task is not None or chat_task is not None or was_chat_task is not None or was_backfill_task is not None or telegram_updates_task is not None:
            stop_event.set()
        if task is not None:
            await task
        if report_task is not None:
            await report_task
        if chat_task is not None:
            await chat_task
        if was_chat_task is not None:
            await was_chat_task
        if was_backfill_task is not None:
            await was_backfill_task
        if telegram_updates_task is not None:
            await telegram_updates_task


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
configure_telemetry(app)
app.include_router(verification_router)
app.mount("/static", StaticFiles(directory="web"), name="static")


PUBLIC_API_PATHS = {"/api/health", "/api/auth/login", "/api/auth/logout", "/api/auth/me"}
PUBLIC_PATHS = {"/"}
PUBLIC_PATH_PREFIXES = ("/static/",)
login_throttle = LoginThrottle()


def _authentication_configured() -> bool:
    return bool(settings.auth_username and settings.auth_password_hash and settings.auth_session_secret)


def _is_public_path(path: str) -> bool:
    return path in PUBLIC_PATHS or path in PUBLIC_API_PATHS or path.startswith(PUBLIC_PATH_PREFIXES)


@app.middleware("http")
async def require_authentication(request: Request, call_next):
    path = request.url.path
    if not _is_public_path(path):
        if not _authentication_configured():
            return JSONResponse({"detail": "Authentication is not configured"}, status_code=503)
        username = read_session(request.cookies.get(settings.auth_cookie_name), settings.auth_session_secret)
        if username != settings.auth_username:
            return JSONResponse({"detail": "Authentication required"}, status_code=401)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    return response


@app.get("/", include_in_schema=False)
async def frontend() -> FileResponse:
    return FileResponse(Path("web/index.html"))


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


def _djinni_browser_config() -> DjinniBrowserConfig:
    return DjinniBrowserConfig(
        base_url=settings.djinni_browser_base_url,
        profile_dir=settings.djinni_browser_profile_dir,
        headless=settings.djinni_browser_headless,
        timeout_seconds=settings.djinni_browser_timeout_seconds,
    )


@app.get("/api/djinni/browser/status")
async def djinni_browser_status() -> dict[str, object]:
    return {
        "enabled": settings.djinni_browser_enabled,
        "profile_dir": settings.djinni_browser_profile_dir,
        "headless": settings.djinni_browser_headless,
        "uses_main_chrome_profile": "google-chrome" in settings.djinni_browser_profile_dir.casefold(),
        "mcp_enabled": False,
    }


@app.get("/api/djinni/browser/account")
async def djinni_browser_account() -> dict[str, object]:
    if not settings.djinni_browser_enabled:
        raise HTTPException(409, "Djinni browser adapter is disabled; set DJINNI_BROWSER_ENABLED=true")
    try:
        async with DjinniBrowserAdapter(_djinni_browser_config()) as adapter:
            profile = await adapter.fetch_profile()
            resumes = await adapter.fetch_resumes()
            applications = await adapter.fetch_application_snapshots()
    except Exception as exc:
        raise HTTPException(503, str(exc)) from exc
    return {
        "profile": {"name": profile.name, "headline": profile.headline, "email": profile.email, "raw_text": profile.raw_text},
        "resumes": [{"name": item.name, "url": item.url, "text": item.text} for item in resumes],
        "applications": [item.__dict__ for item in applications],
    }


@app.get("/api/djinni/browser/jobs")
async def djinni_browser_jobs(search_url: str | None = None) -> list[dict[str, object]]:
    if not settings.djinni_browser_enabled:
        raise HTTPException(409, "Djinni browser adapter is disabled; set DJINNI_BROWSER_ENABLED=true")
    try:
        async with DjinniBrowserAdapter(_djinni_browser_config()) as adapter:
            postings = await adapter.fetch_jobs(search_url)
    except Exception as exc:
        raise HTTPException(503, str(exc)) from exc
    return [item.__dict__ for item in postings]


@app.post("/api/djinni/browser/jobs/ingest")
async def ingest_djinni_browser_jobs(search_url: str | None = None, db: Session = Depends(get_db)) -> dict[str, int]:
    if not settings.djinni_browser_enabled:
        raise HTTPException(409, "Djinni browser adapter is disabled; set DJINNI_BROWSER_ENABLED=true")
    try:
        async with DjinniBrowserAdapter(_djinni_browser_config()) as adapter:
            postings = await adapter.fetch_jobs(search_url)
    except Exception as exc:
        raise HTTPException(503, str(exc)) from exc
    ingested = 0
    for parsed in postings:
        ingest_posting(parsed, db)
        ingested += 1
    return {"received": len(postings), "ingested": ingested}


@app.post("/api/auth/login")
async def login(request: Request) -> JSONResponse:
    if not _authentication_configured():
        return JSONResponse({"detail": "Authentication is not configured"}, status_code=503)

    client_key = request.client.host if request.client else "unknown"
    if login_throttle.is_blocked(client_key):
        return JSONResponse({"detail": "Too many failed login attempts. Try again later."}, status_code=429)

    try:
        payload = await request.json()
    except ValueError as exc:
        raise HTTPException(400, "Invalid JSON") from exc

    username = str(payload.get("username", ""))
    password = str(payload.get("password", ""))
    username_ok = hmac.compare_digest(username, settings.auth_username)
    password_ok = verify_password(password, settings.auth_password_hash)
    if not (username_ok and password_ok):
        login_throttle.record_failure(client_key)
        return JSONResponse({"detail": "Invalid credentials"}, status_code=401)

    login_throttle.reset(client_key)
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",", 1)[0].strip().lower()
    secure_cookie = forwarded_proto == "https" or request.url.scheme == "https"
    response = JSONResponse({"authenticated": True, "username": settings.auth_username})
    response.set_cookie(
        settings.auth_cookie_name,
        create_session(settings.auth_username, settings.auth_session_secret),
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=SESSION_TTL_SECONDS,
        path="/",
    )
    return response


@app.get("/api/auth/me")
async def auth_me(request: Request) -> JSONResponse:
    if not _authentication_configured():
        return JSONResponse({"detail": "Authentication is not configured"}, status_code=503)
    username = read_session(request.cookies.get(settings.auth_cookie_name), settings.auth_session_secret)
    if username is None:
        return JSONResponse({"detail": "Authentication required"}, status_code=401)
    return JSONResponse({"authenticated": True, "username": username})


@app.post("/api/auth/logout")
async def logout() -> JSONResponse:
    response = JSONResponse({"authenticated": False})
    response.delete_cookie(settings.auth_cookie_name, path="/")
    return response


@app.get("/api/embedding-benchmark")
async def embedding_benchmark() -> dict[str, object]:
    return load_embedding_benchmark()


@app.get("/api/agent/model-status")
async def model_status() -> dict[str, object]:
    return {
        "enabled": settings.local_llm_enabled,
        "provider": "ollama_local" if settings.local_llm_enabled else None,
        "model": settings.local_llm_model if settings.local_llm_enabled else None,
        "endpoint": settings.local_llm_base_url if settings.local_llm_enabled else None,
        "external_provider": False,
    }


@app.post("/api/agent/answer")
async def answer_application_question(payload: LocalAnswerRequest, db: Session = Depends(get_db)) -> dict[str, object]:
    if not settings.local_llm_enabled:
        raise HTTPException(409, "Local model is disabled; enable LOCAL_LLM_ENABLED for this machine only")
    vacancy = db.get(Vacancy, payload.vacancy_id) if payload.vacancy_id is not None else None
    if payload.vacancy_id is not None and vacancy is None:
        raise HTTPException(404, "Vacancy not found")
    facts = list(db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
    evidence = [fact.fact for fact in facts]
    context = f"{vacancy.role_title}\n{vacancy.description or ''}" if vacancy else None
    prompt = build_evidence_prompt(payload.question, evidence, context)
    try:
        result = OllamaProvider(settings.local_llm_base_url, settings.local_llm_model, settings.local_llm_timeout_seconds).generate(prompt)
    except Exception as exc:
        raise HTTPException(503, f"Local model unavailable: {exc}") from exc
    return {"answer": result.text, "model": result.model, "requires_user_input": result.text.strip() == "NEEDS_USER_INPUT"}


@app.get("/api/agent/status")
async def agent_status(db: Session = Depends(get_db)) -> dict[str, object]:
    latest = db.scalar(select(AgentRun).order_by(AgentRun.id.desc()))
    pending = db.scalar(select(func.count(Notification.id)).where(Notification.status == "pending")) or 0
    return {
        "enabled": settings.autonomous_agent_enabled,
        "poll_interval_minutes": settings.autonomous_poll_interval_minutes,
        "latest_run": {"id": latest.id, "status": latest.status, "summary": latest.summary} if latest else None,
        "pending_notifications": pending,
    }


@app.post("/api/agent/run", status_code=201)
async def run_agent_once(db: Session = Depends(get_db)) -> dict[str, object]:
    summary = AgentOrchestrator(db).run_once()
    if settings.autonomous_auto_submit:
        summary["submission"] = await submit_ready_applications(db)
    return summary


@app.get("/api/notifications")
async def list_notifications(status: str = "pending", db: Session = Depends(get_db)) -> list[dict[str, object]]:
    items = list(db.scalars(select(Notification).where(Notification.status == status).order_by(Notification.created_at.desc())))
    return [{"id": item.id, "kind": item.kind, "title": item.title, "body": item.body, "status": item.status, "application_id": item.application_id, "created_at": item.created_at} for item in items]


@app.post("/api/notifications/{notification_id}/acknowledge")
async def acknowledge_notification(notification_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    item = db.get(Notification, notification_id)
    if item is None:
        raise HTTPException(404, "Notification not found")
    item.status = "acknowledged"
    item.acknowledged_at = datetime.utcnow()
    db.commit()
    return {"id": item.id, "status": item.status}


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


@app.post("/api/search-profiles", response_model=SearchProfileRead, status_code=201)
async def create_search_profile(payload: SearchProfileCreate, db: Session = Depends(get_db)) -> SearchProfile:
    if payload.resume_profile_id is not None and db.get(ResumeProfile, payload.resume_profile_id) is None:
        raise HTTPException(404, "Resume profile not found")
    item = SearchProfile(**payload.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Search profile already exists") from exc
    db.refresh(item)
    return item


@app.get("/api/search-profiles", response_model=list[SearchProfileRead])
async def list_search_profiles(db: Session = Depends(get_db)) -> list[SearchProfile]:
    return list(db.scalars(select(SearchProfile).order_by(SearchProfile.enabled.desc(), SearchProfile.name)))


@app.patch("/api/search-profiles/{profile_id}", response_model=SearchProfileRead)
async def update_search_profile(profile_id: int, payload: SearchProfileCreate, db: Session = Depends(get_db)) -> SearchProfile:
    item = db.get(SearchProfile, profile_id)
    if item is None:
        raise HTTPException(404, "Search profile not found")
    if payload.resume_profile_id is not None and db.get(ResumeProfile, payload.resume_profile_id) is None:
        raise HTTPException(404, "Resume profile not found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/calendar/settings")
async def calendar_settings() -> dict[str, int]:
    return {"minimum_preparation_hours": settings.interview_min_prep_hours, "same_topic_gap_minutes": settings.interview_same_topic_gap_minutes, "different_topic_gap_hours": settings.interview_different_topic_gap_hours}


def _google_calendar_provider() -> GoogleCalendarProvider:
    if not settings.google_calendar_enabled:
        raise HTTPException(409, "Google Calendar is disabled; set GOOGLE_CALENDAR_ENABLED=true")
    return GoogleCalendarProvider(
        client_secrets_path=settings.google_calendar_client_secrets_path,
        token_path=settings.google_calendar_token_path,
        redirect_uri=settings.google_calendar_redirect_uri,
        calendar_id=settings.google_calendar_id,
    )


@app.get("/api/calendar/status")
async def google_calendar_status() -> dict[str, object]:
    if not settings.google_calendar_enabled:
        return {"enabled": False, "configured": False, "authorized": False}
    provider = _google_calendar_provider()
    try:
        authorized = await asyncio.to_thread(provider.is_authorized)
        return {"enabled": True, "configured": True, "authorized": authorized, "calendar_id": settings.google_calendar_id}
    except (GoogleCalendarConfigurationError, GoogleCalendarAuthorizationError) as exc:
        return {"enabled": True, "configured": False, "authorized": False, "error": str(exc)}


@app.get("/api/calendar/oauth/start")
async def google_calendar_oauth_start(request: Request) -> RedirectResponse:
    username = read_session(request.cookies.get(settings.auth_cookie_name), settings.auth_session_secret)
    if username != settings.auth_username:
        raise HTTPException(401, "Authentication required")
    provider = _google_calendar_provider()
    if not settings.auth_session_secret:
        raise HTTPException(503, "Authentication session secret is not configured")
    try:
        state = oauth_state(settings.auth_session_secret, username)
        url = await asyncio.to_thread(provider.authorization_url, state)
    except GoogleCalendarConfigurationError as exc:
        raise HTTPException(409, str(exc)) from exc
    return RedirectResponse(url)


@app.get("/api/calendar/oauth/callback")
async def google_calendar_oauth_callback(request: Request, code: str | None = None, state: str | None = None, error: str | None = None) -> HTMLResponse:
    username = read_session(request.cookies.get(settings.auth_cookie_name), settings.auth_session_secret)
    if username != settings.auth_username:
        raise HTTPException(401, "Authentication required")
    if error:
        return HTMLResponse(f"Google Calendar authorization was declined: {error}", status_code=400)
    if not code or not state or not validate_oauth_state(settings.auth_session_secret, username, state):
        raise HTTPException(400, "Invalid or expired Google Calendar OAuth state")
    try:
        await asyncio.to_thread(_google_calendar_provider().complete_authorization, code, state)
    except (GoogleCalendarConfigurationError, GoogleCalendarAuthorizationError) as exc:
        logger.exception("Google Calendar OAuth callback failed: %s", exc)
        raise HTTPException(502, str(exc)) from exc
    return HTMLResponse("<h1>Google Calendar connected</h1><p>You can close this window and return to Career Assistant.</p>")


@app.post("/api/interviews/{interview_id}/calendar", response_model=InterviewRead)
async def publish_interview_to_google_calendar(interview_id: int, payload: CalendarActionRequest, db: Session = Depends(get_db)) -> Interview:
    if not payload.user_confirmed:
        raise HTTPException(409, "Explicit confirmation is required before creating a calendar event")
    item = db.get(Interview, interview_id)
    if item is None:
        raise HTTPException(404, "Interview not found")
    if item.external_event_id:
        raise HTTPException(409, "Interview is already linked to a calendar event")
    provider = _google_calendar_provider()
    try:
        existing = await asyncio.to_thread(provider.list_events, item.starts_at, item.ends_at)
    except (GoogleCalendarConfigurationError, GoogleCalendarAuthorizationError) as exc:
        raise HTTPException(409, str(exc)) from exc
    slot = InterviewSlot(item.starts_at, item.ends_at, item.title, item.topic, item.resume_profile_id)
    decision = evaluate_slot(datetime.utcnow(), slot, existing, PlannerSettings())
    if not decision.can_book:
        raise HTTPException(409, decision.reason)
    try:
        item.external_event_id = await asyncio.to_thread(provider.create_event, slot)
    except (GoogleCalendarConfigurationError, GoogleCalendarAuthorizationError) as exc:
        raise HTTPException(502, str(exc)) from exc
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/interviews", response_model=list[InterviewRead])
async def list_interviews(db: Session = Depends(get_db)) -> list[Interview]:
    return list(db.scalars(select(Interview).order_by(Interview.starts_at)))


@app.post("/api/interviews", response_model=InterviewRead, status_code=201)
async def create_interview(payload: InterviewCreate, db: Session = Depends(get_db)) -> Interview:
    starts_at = payload.starts_at.astimezone(timezone.utc).replace(tzinfo=None) if payload.starts_at.tzinfo else payload.starts_at
    ends_at = payload.ends_at.astimezone(timezone.utc).replace(tzinfo=None) if payload.ends_at.tzinfo else payload.ends_at
    if ends_at <= starts_at:
        raise HTTPException(422, "Interview must end after it starts")
    if db.get(Application, payload.application_id) is None:
        raise HTTPException(404, "Application not found")
    existing = list(db.scalars(select(Interview).where(Interview.status != "cancelled")))
    events = [CalendarEvent(item.starts_at, item.ends_at, item.title, item.topic, item.resume_profile_id) for item in existing]
    slot = InterviewSlot(starts_at, ends_at, payload.title, payload.topic, payload.resume_profile_id)
    decision = evaluate_slot(datetime.utcnow(), slot, events, PlannerSettings())
    if not decision.can_book:
        raise HTTPException(409, decision.reason)
    item = Interview(**payload.model_dump(exclude={"starts_at", "ends_at"}), starts_at=starts_at, ends_at=ends_at, preparation_hours=settings.interview_min_prep_hours)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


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


@app.get("/api/vacancies/{vacancy_id}/score")
async def score_vacancy_endpoint(vacancy_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(404, "Vacancy not found")
    roles = list(db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
    resumes = list(db.scalars(select(ResumeProfile).where(ResumeProfile.status != "archived")))
    facts = list(db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
    return score_vacancy(vacancy, roles, resumes, facts).as_dict()


@app.post("/api/vacancies/{vacancy_id}/semantic-match")
async def semantic_match_endpoint(vacancy_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(404, "Vacancy not found")
    return match_vacancy(db, vacancy)


@app.get("/api/vacancies/{vacancy_id}/matching-review")
async def matching_review_endpoint(vacancy_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(404, "Vacancy not found")
    rows = list(db.scalars(select(SemanticMatch).where(SemanticMatch.vacancy_id == vacancy_id).order_by(SemanticMatch.score.desc())))
    if not rows:
        return {"status": "NEEDS_USER_INPUT", "reason": "No persisted semantic ranking is available; run matching before review", "vacancy_id": vacancy_id, "ranking": []}
    profiles = {profile.id: profile.name for profile in db.scalars(select(ResumeProfile).where(ResumeProfile.id.in_([row.resume_profile_id for row in rows])))}
    ranking = [{"resume_profile_id": row.resume_profile_id, "resume_profile_name": profiles.get(row.resume_profile_id, f"CV #{row.resume_profile_id}"), "status": row.status, "score": row.score, "model": {"name": row.model_name, "version": row.model_version, "dimension": row.dimension}, "components": row.components, "explanation": row.explanation} for row in rows]
    eligible = [row for row in rows if row.status == "ELIGIBLE"]
    margin = (eligible[0].score - eligible[1].score) if len(eligible) > 1 else (eligible[0].score if eligible else 0.0)
    confident = bool(eligible) and eligible[0].score >= settings.semantic_match_min_score and margin >= settings.semantic_match_min_margin
    applications = list(db.scalars(select(Application).where(Application.vacancy_id == vacancy_id).order_by(Application.id.desc())))
    return {"status": "MATCHED" if confident else "NEEDS_USER_INPUT", "reason": None if confident else "Top CV is not sufficiently separated from the next eligible CV", "vacancy_id": vacancy_id, "vacancy_title": vacancy.role_title, "thresholds": {"min_score": settings.semantic_match_min_score, "min_margin": settings.semantic_match_min_margin}, "top_score": eligible[0].score if eligible else None, "margin": margin, "application_statuses": [{"id": item.id, "status": item.status} for item in applications], "ranking": ranking}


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


@app.get("/api/postings", response_model=list[PostingRead])
async def list_postings(db: Session = Depends(get_db)) -> list[VacancyPosting]:
    return list(db.scalars(select(VacancyPosting).order_by(VacancyPosting.last_seen_at.desc())))


@app.post("/api/applications", response_model=ApplicationRead, status_code=201)
async def create_application(payload: ApplicationCreate, db: Session = Depends(get_db)) -> Application:
    if payload.status == "submitted" and (not payload.submission_reference or payload.submission_confirmed_at is None):
        raise HTTPException(422, "submitted requires a confirmed submission_reference and submission_confirmed_at")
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
    allowed = {"draft", "ready_for_submission", "needs_attention", "submitted", "follow_up", "interview", "offer", "rejected", "withdrawn"}
    if payload.status not in allowed:
        raise HTTPException(422, "Unsupported application status")
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    if payload.status == "submitted":
        raise HTTPException(422, "Use /confirm-submission with an external confirmation reference")
    previous = application.status
    if previous == payload.status:
        return application
    application.status = payload.status
    db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status=payload.status, note=payload.note))
    db.commit()
    db.refresh(application)
    return application


@app.post("/api/applications/{application_id}/confirm-submission", response_model=ApplicationRead)
async def confirm_submission(application_id: int, submission_reference: str, db: Session = Depends(get_db)) -> Application:
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    if application.status == "submitted":
        return application
    if application.status not in {"draft", "ready_for_submission", "needs_attention"}:
        raise HTTPException(422, "Only draft, ready_for_submission or needs_attention applications can be confirmed")
    previous = application.status
    application.status = "submitted"
    application.submission_reference = submission_reference
    application.submission_confirmed_at = datetime.utcnow()
    application.submitted_at = application.submission_confirmed_at
    db.add(ApplicationStatusHistory(application_id=application.id, from_status=previous, to_status="submitted", note=f"External submission confirmed: {submission_reference}"))
    db.commit()
    db.refresh(application)
    return application


@app.post("/api/applications/{application_id}/submit/djinni")
async def submit_djinni_application_now(application_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(404, "Application not found")
    if application.submission_platform != "djinni":
        raise HTTPException(422, "Only Djinni applications can be submitted through this endpoint")
    if application.status not in {"draft", "ready_for_submission", "needs_attention", "withdrawn"}:
        raise HTTPException(422, "Only draft, ready_for_submission, needs_attention or withdrawn applications can be (re)submitted")
    try:
        outcome, detail = await submit_single_application(db, application)
    except DjinniBrowserError as exc:
        raise HTTPException(503, str(exc)) from exc
    db.refresh(application)
    return {"id": application.id, "status": application.status, "outcome": outcome, "detail": detail}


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


_APPLICATION_RESUME_OPTIONS = (selectinload(Application.resume_version).selectinload(ResumeVersion.resume_profile),)


@app.get("/api/vacancies/{vacancy_id}/applications", response_model=list[ApplicationRead])
async def list_applications(vacancy_id: int, db: Session = Depends(get_db)) -> list[Application]:
    if db.get(Vacancy, vacancy_id) is None:
        raise HTTPException(404, "Vacancy not found")
    return list(db.scalars(select(Application).where(Application.vacancy_id == vacancy_id).order_by(Application.created_at).options(*_APPLICATION_RESUME_OPTIONS)))


@app.get("/api/applications", response_model=list[ApplicationRead])
async def list_all_applications(db: Session = Depends(get_db)) -> list[Application]:
    return list(db.scalars(select(Application).order_by(Application.created_at.desc()).options(*_APPLICATION_RESUME_OPTIONS)))

