from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    app_name: str = "Job Search Assistant"
    debug: bool = False
    otel_enabled: bool = False
    otel_service_name: str = "job-search-assistant"
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    interview_min_prep_hours: int = 10
    interview_same_topic_gap_minutes: int = 10
    interview_different_topic_gap_hours: int = 5
    autonomous_agent_enabled: bool = False
    autonomous_poll_interval_minutes: int = 45
    autonomous_auto_submit: bool = True
    # Applications scoring at or above this threshold are submitted
    # automatically; lower-scoring suitable vacancies are drafted and sent to
    # Telegram for manual review.
    autonomous_auto_submit_min_score: int = 80
    # Semantic confidence is a second, independent gate. The owner explicitly
    # wants applications below 0.6 confidence to stay manual even when the
    # keyword score is high.
    autonomous_auto_submit_min_confidence: float = 0.60
    candidate_min_salary_usd: int = 4000
    answer_bank_path: str = "data/answer_bank.yaml"
    telegram_enabled: bool = False
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    telegram_hourly_report_enabled: bool = True
    telegram_grey_zone_min: float = 0.50
    telegram_grey_zone_max: float = 0.79
    # A relevant vacancy that fails a hard requirement is surfaced for a manual
    # decision instead of being silently dropped.
    telegram_manual_review_min_score: int = 50
    # How often the "✅ Отметить решённым" buttons under Telegram messages are
    # checked for presses (short-poll getUpdates; no public webhook is set up).
    telegram_updates_poll_seconds: int = 5
    dou_automation_consent: bool = False
    local_llm_enabled: bool = False
    local_llm_base_url: str = "http://127.0.0.1:11434"
    local_llm_allow_private_network: bool = False
    local_llm_model: str = "qwen2.5:3b"
    local_llm_timeout_seconds: float = 30.0
    embedding_model: str = "mxbai-embed-large"
    embedding_model_version: str = "latest"
    embedding_dimension: int = 1024
    embedding_timeout_seconds: float = 300.0
    semantic_match_min_score: float = 0.50
    semantic_match_min_margin: float = 0.05
    semantic_match_min_technical: float = 0.55
    djinni_browser_enabled: bool = False
    djinni_browser_base_url: str = "https://djinni.co"
    djinni_browser_profile_dir: str = ".runtime/djinni-playwright-profile"
    djinni_browser_headless: bool = False
    djinni_browser_timeout_seconds: float = 30.0
    djinni_chat_monitor_enabled: bool = True
    djinni_chat_poll_seconds: int = 60
    djinni_chat_full_sync_minutes: int = 15
    # Answer template recruiter questions from the candidate's documents. Any
    # question without a verified answer still goes to the user.
    djinni_auto_answer_recruiter_questions: bool = True
    # Public title-search backfill closes the gap left by Djinni's RSS window,
    # which only exposes the newest ~100 postings.
    djinni_search_backfill_enabled: bool = True
    djinni_search_backfill_interval_minutes: int = 180
    djinni_search_backfill_max_pages: int = 3
    djinni_search_backfill_max_new_per_run: int = 40
    workatastartup_browser_enabled: bool = False
    workatastartup_browser_base_url: str = "https://www.workatastartup.com"
    workatastartup_browser_profile_dir: str = ".runtime/workatastartup-playwright-profile"
    workatastartup_browser_headless: bool = False
    workatastartup_browser_timeout_seconds: float = 30.0
    workatastartup_role: str = "eng"
    # "ai" is the site's own narrow AI-vertical tag and misses roles our own
    # scoring would otherwise recognize as relevant (e.g. "Software Engineer
    # - AI"); "any" leaves that judgment to score_vacancy/_vacancy_matches_role.
    workatastartup_role_type: str = "any"
    workatastartup_us_visa_not_required: bool = True
    # Stages the site itself reports once a company has raised outside money;
    # a company with no stage label has disclosed no funding at all.
    workatastartup_company_stages: str = "seed,series_a,growth,scale"
    workatastartup_backfill_enabled: bool = False
    workatastartup_backfill_interval_minutes: int = 180
    workatastartup_chat_monitor_enabled: bool = False
    workatastartup_chat_poll_seconds: int = 120
    google_calendar_enabled: bool = False
    google_calendar_client_secrets_path: str = ".runtime/google-calendar/client-secrets.json"
    google_calendar_token_path: str = ".runtime/google-calendar/token.json"
    google_calendar_redirect_uri: str = "https://career.jobplace.com.ua/api/calendar/oauth/callback"
    google_calendar_id: str = "primary"
    auth_username: str = ""
    auth_password_hash: str = ""
    auth_session_secret: str = ""
    auth_cookie_name: str = "career_assistant_session"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

