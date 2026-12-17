from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class ApplicationStatus(StrEnum):
    DRAFT = "draft"
    READY_FOR_SUBMISSION = "ready_for_submission"
    NEEDS_ATTENTION = "needs_attention"
    SUBMITTED = "submitted"
    FOLLOW_UP = "follow_up"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class Company(Base):
    __tablename__ = "companies"
    __table_args__ = (UniqueConstraint("normalized_name", name="uq_company_normalized_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    aliases: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    vacancies: Mapped[list["Vacancy"]] = relationship(back_populates="company")


class Vacancy(Base):
    __tablename__ = "vacancies"
    __table_args__ = (UniqueConstraint("company_id", "normalized_role_title", name="uq_vacancy_identity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False, index=True)
    role_title: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_role_title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(255))
    work_format: Mapped[str | None] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50), default="open", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    company: Mapped[Company] = relationship(back_populates="vacancies")
    postings: Mapped[list["VacancyPosting"]] = relationship(back_populates="vacancy", cascade="all, delete-orphan", foreign_keys="VacancyPosting.vacancy_id")
    applications: Mapped[list["Application"]] = relationship(back_populates="vacancy", cascade="all, delete-orphan")


class VacancyPosting(Base):
    __tablename__ = "vacancy_postings"
    __table_args__ = (UniqueConstraint("platform", "external_job_id", name="uq_posting_external"), UniqueConstraint("platform", "normalized_posting_url", name="uq_posting_url"))

    id: Mapped[int] = mapped_column(primary_key=True)
    vacancy_id: Mapped[int | None] = mapped_column(ForeignKey("vacancies.id"), index=True)
    suggested_vacancy_id: Mapped[int | None] = mapped_column(ForeignKey("vacancies.id"), index=True)
    platform: Mapped[str] = mapped_column(String(100), nullable=False)
    external_job_id: Mapped[str | None] = mapped_column(String(255))
    posting_url: Mapped[str | None] = mapped_column(String(1000))
    normalized_posting_url: Mapped[str | None] = mapped_column(String(1000), index=True)
    application_url: Mapped[str | None] = mapped_column(String(1000))
    raw_title: Mapped[str | None] = mapped_column(String(500))
    source_company_name: Mapped[str | None] = mapped_column(String(255))
    source_role_title: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="confirmed", nullable=False)
    similarity_score: Mapped[float | None] = mapped_column(Float)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    vacancy: Mapped[Vacancy | None] = relationship(back_populates="postings", foreign_keys=[vacancy_id])
    suggested_vacancy: Mapped[Vacancy | None] = relationship(foreign_keys=[suggested_vacancy_id])
    applications: Mapped[list["Application"]] = relationship(back_populates="posting")


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    vacancy_id: Mapped[int] = mapped_column(ForeignKey("vacancies.id"), nullable=False, index=True)
    posting_id: Mapped[int | None] = mapped_column(ForeignKey("vacancy_postings.id"))
    submission_platform: Mapped[str | None] = mapped_column(String(100))
    submission_url: Mapped[str | None] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(50), default=ApplicationStatus.DRAFT, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime)
    submission_reference: Mapped[str | None] = mapped_column(String(500))
    submission_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime)
    cover_letter: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    resume_version_id: Mapped[int | None] = mapped_column(ForeignKey("resume_versions.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    vacancy: Mapped[Vacancy] = relationship(back_populates="applications")
    posting: Mapped[VacancyPosting | None] = relationship(back_populates="applications")
    resume_version: Mapped["ResumeVersion | None"] = relationship()

    @property
    def resume_profile_id(self) -> int | None:
        return self.resume_version.resume_profile_id if self.resume_version else None

    @property
    def resume_profile_name(self) -> str | None:
        return self.resume_version.resume_profile.name if self.resume_version else None

    @property
    def resume_version_number(self) -> int | None:
        return self.resume_version.version_number if self.resume_version else None
    status_history: Mapped[list["ApplicationStatusHistory"]] = relationship(back_populates="application", cascade="all, delete-orphan")


class ApplicationStatusHistory(Base):
    __tablename__ = "application_status_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable=False, index=True)
    from_status: Mapped[str | None] = mapped_column(String(50))
    to_status: Mapped[str] = mapped_column(String(50), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    note: Mapped[str | None] = mapped_column(Text)
    application: Mapped[Application] = relationship(back_populates="status_history")


class RoleProfile(Base):
    __tablename__ = "role_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    canonical_title: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    aliases: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    priority: Mapped[int] = mapped_column(default=2, nullable=False)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    associated_resume_profile_id: Mapped[int | None] = mapped_column(ForeignKey("resume_profiles.id"))


class SearchProfile(Base):
    __tablename__ = "search_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    include_keywords: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    exclude_keywords: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    location_keywords: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    work_formats: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    min_score: Mapped[int] = mapped_column(default=55, nullable=False)
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    resume_profile_id: Mapped[int | None] = mapped_column(ForeignKey("resume_profiles.id"))


class JobSource(Base):
    __tablename__ = "job_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    base_url: Mapped[str | None] = mapped_column(String(500))
    enabled: Mapped[bool] = mapped_column(default=True, nullable=False)
    priority: Mapped[int] = mapped_column(default=2, nullable=False)
    collection_method: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class ResumeProfile(Base):
    __tablename__ = "resume_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_titles: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    markdown_content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    versions: Mapped[list["ResumeVersion"]] = relationship(back_populates="resume_profile", cascade="all, delete-orphan")


class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    resume_profile_id: Mapped[int] = mapped_column(ForeignKey("resume_profiles.id"), nullable=False, index=True)
    vacancy_id: Mapped[int | None] = mapped_column(ForeignKey("vacancies.id"), index=True)
    version_number: Mapped[int] = mapped_column(nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    generation_method: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    used_fact_ids: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    gap_analysis: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    resume_profile: Mapped[ResumeProfile] = relationship(back_populates="versions")


class CandidateFact(Base):
    __tablename__ = "candidate_facts"

    id: Mapped[int] = mapped_column(primary_key=True)
    fact: Mapped[str] = mapped_column(Text, nullable=False)
    source_document: Mapped[str] = mapped_column(String(500), nullable=False)
    source_section: Mapped[str | None] = mapped_column(String(255))
    evidence_status: Mapped[str] = mapped_column(String(50), nullable=False)
    project: Mapped[str | None] = mapped_column(String(255))
    confidence: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    confirmed: Mapped[bool] = mapped_column(default=False, nullable=False)


class EmbeddingCache(Base):
    __tablename__ = "embedding_cache"
    __table_args__ = (UniqueConstraint("chunk_type", "source", "entity_id", "text_hash", "model_name", "model_version", name="uq_embedding_cache_identity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chunk_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(500), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(255))
    text_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    model_version: Mapped[str] = mapped_column(String(100), nullable=False)
    dimension: Mapped[int] = mapped_column(nullable=False)
    embedding: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class SemanticMatch(Base):
    __tablename__ = "semantic_matches"
    __table_args__ = (UniqueConstraint("vacancy_id", "resume_profile_id", "model_name", "model_version", name="uq_semantic_match_run"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    vacancy_id: Mapped[int] = mapped_column(ForeignKey("vacancies.id"), nullable=False, index=True)
    resume_profile_id: Mapped[int] = mapped_column(ForeignKey("resume_profiles.id"), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    model_version: Mapped[str] = mapped_column(String(100), nullable=False)
    dimension: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    components: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    explanation: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), nullable=False, index=True)
    resume_profile_id: Mapped[int | None] = mapped_column(ForeignKey("resume_profiles.id"), index=True)
    external_event_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="planned", nullable=False)
    preparation_hours: Mapped[int] = mapped_column(default=10, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="running")
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(100), nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    application_id: Mapped[int | None] = mapped_column(ForeignKey("applications.id"), index=True)
    telegram_message_id: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime)


class TelegramBotState(Base):
    """Tracks which Telegram updates (button presses) have already been processed."""

    __tablename__ = "telegram_bot_state"

    id: Mapped[int] = mapped_column(primary_key=True)
    last_update_id: Mapped[int | None] = mapped_column()


class DjinniChatMonitorState(Base):
    __tablename__ = "djinni_chat_monitor_state"

    id: Mapped[int] = mapped_column(primary_key=True)
    initialized_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_full_sync_at: Mapped[datetime | None] = mapped_column(DateTime)


class DjinniChatThread(Base):
    __tablename__ = "djinni_chat_threads"

    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    url: Mapped[str | None] = mapped_column(String(1000))
    company: Mapped[str | None] = mapped_column(String(255))
    recruiter: Mapped[str | None] = mapped_column(String(255))
    vacancy_title: Mapped[str | None] = mapped_column(String(500))
    last_preview: Mapped[str | None] = mapped_column(Text)
    last_preview_is_own: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_incoming_at: Mapped[datetime | None] = mapped_column(DateTime)


class DjinniChatMessage(Base):
    __tablename__ = "djinni_chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    external_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    direction: Mapped[str] = mapped_column(String(20), nullable=False)
    sender: Mapped[str | None] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sent_at_raw: Mapped[str | None] = mapped_column(String(100))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime)
    alert_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    baseline: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    notified_at: Mapped[datetime | None] = mapped_column(DateTime)


class WorkAtStartupChatMonitorState(Base):
    __tablename__ = "workatastartup_chat_monitor_state"

    id: Mapped[int] = mapped_column(primary_key=True)
    initialized_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_full_sync_at: Mapped[datetime | None] = mapped_column(DateTime)


class WorkAtStartupChatThread(Base):
    __tablename__ = "workatastartup_chat_threads"

    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    url: Mapped[str | None] = mapped_column(String(1000))
    company: Mapped[str | None] = mapped_column(String(255))
    last_preview: Mapped[str | None] = mapped_column(Text)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_incoming_at: Mapped[datetime | None] = mapped_column(DateTime)


class WorkAtStartupChatMessage(Base):
    __tablename__ = "workatastartup_chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    external_id: Mapped[str] = mapped_column(String(300), nullable=False, unique=True)
    direction: Mapped[str] = mapped_column(String(20), nullable=False)
    sender: Mapped[str | None] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sent_at_raw: Mapped[str | None] = mapped_column(String(100))
    alert_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    baseline: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    notified_at: Mapped[datetime | None] = mapped_column(DateTime)

