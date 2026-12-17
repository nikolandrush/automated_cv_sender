from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    website: str | None = None
    aliases: list[str] = Field(default_factory=list)


class CompanyRead(CompanyCreate):
    id: int
    normalized_name: str
    aliases: str | None = None
    model_config = ConfigDict(from_attributes=True)


class VacancyCreate(BaseModel):
    company_id: int
    role_title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    location: str | None = None
    work_format: str | None = None


class VacancyRead(VacancyCreate):
    id: int
    normalized_role_title: str
    status: str
    model_config = ConfigDict(from_attributes=True)


class PostingCreate(BaseModel):
    vacancy_id: int
    platform: str
    external_job_id: str | None = None
    posting_url: str | None = None
    normalized_posting_url: str | None = None
    suggested_vacancy_id: int | None = None
    status: str = "confirmed"
    similarity_score: float | None = None
    source_company_name: str | None = None
    source_role_title: str | None = None
    application_url: str | None = None
    raw_title: str | None = None


class PostingRead(PostingCreate):
    id: int
    vacancy_id: int | None = None
    model_config = ConfigDict(from_attributes=True)


class ApplicationCreate(BaseModel):
    vacancy_id: int
    posting_id: int | None = None
    submission_platform: str | None = None
    submission_url: str | None = None
    status: str = "draft"
    submitted_at: datetime | None = None
    submission_reference: str | None = None
    submission_confirmed_at: datetime | None = None
    cover_letter: str | None = None
    notes: str | None = None
    resume_version_id: int | None = None
    allow_duplicate: bool = False


class ApplicationRead(ApplicationCreate):
    id: int
    resume_profile_id: int | None = None
    resume_profile_name: str | None = None
    resume_version_number: int | None = None
    model_config = ConfigDict(from_attributes=True)


class ApplicationStatusUpdate(BaseModel):
    status: str
    note: str | None = None


class ApplicationStatusHistoryRead(BaseModel):
    id: int
    application_id: int
    from_status: str | None
    to_status: str
    note: str | None
    model_config = ConfigDict(from_attributes=True)


class IngestPostingRequest(BaseModel):
    source_url: str | None = None
    payload: str


class IngestPostingResponse(BaseModel):
    vacancy: VacancyRead | None
    posting: PostingRead
    match_type: str
    idempotency_warning: str | None = None


class RoleProfileCreate(BaseModel):
    canonical_title: str
    aliases: list[str] = Field(default_factory=list)
    description: str | None = None
    priority: int = 2
    enabled: bool = True
    associated_resume_profile_id: int | None = None


class RoleProfileRead(RoleProfileCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class SearchProfileCreate(BaseModel):
    name: str
    include_keywords: list[str] = Field(default_factory=list)
    exclude_keywords: list[str] = Field(default_factory=list)
    location_keywords: list[str] = Field(default_factory=list)
    work_formats: list[str] = Field(default_factory=list)
    min_score: int = Field(default=55, ge=0, le=100)
    enabled: bool = True
    resume_profile_id: int | None = None


class SearchProfileRead(SearchProfileCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class InterviewCreate(BaseModel):
    application_id: int
    resume_profile_id: int | None = None
    title: str = Field(min_length=1, max_length=500)
    topic: str = Field(min_length=1, max_length=255)
    starts_at: datetime
    ends_at: datetime
    status: str = "planned"


class InterviewRead(InterviewCreate):
    id: int
    external_event_id: str | None = None
    preparation_hours: int
    model_config = ConfigDict(from_attributes=True)


class CalendarActionRequest(BaseModel):
    user_confirmed: bool = False


class JobSourceCreate(BaseModel):
    name: str
    base_url: str | None = None
    enabled: bool = True
    priority: int = 2
    collection_method: str = "manual"
    notes: str | None = None


class JobSourceRead(JobSourceCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class ResumeProfileCreate(BaseModel):
    slug: str
    name: str
    target_titles: list[str] = Field(default_factory=list)
    summary: str | None = None
    markdown_content: str
    status: str = "draft"


class ResumeProfileRead(ResumeProfileCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class ResumeVersionCreate(BaseModel):
    resume_profile_id: int
    vacancy_id: int | None = None
    content: str
    generation_method: str = "manual"
    status: str = "draft"
    used_fact_ids: list[int] = Field(default_factory=list)
    gap_analysis: dict = Field(default_factory=dict)


class ResumeVersionRead(ResumeVersionCreate):
    id: int
    version_number: int
    model_config = ConfigDict(from_attributes=True)


class ResumeGenerateRequest(BaseModel):
    vacancy_id: int | None = None
    provider: str = "draft_copy"


class CandidateFactCreate(BaseModel):
    fact: str
    source_document: str
    source_section: str | None = None
    evidence_status: str
    project: str | None = None
    confidence: str = "medium"
    confirmed: bool = False


class CandidateFactRead(CandidateFactCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class LocalAnswerRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    vacancy_id: int | None = None

