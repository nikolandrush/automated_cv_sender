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
    dou_automation_consent: bool = False
    local_llm_enabled: bool = False
    local_llm_base_url: str = "http://127.0.0.1:11434"
    local_llm_model: str = "qwen2.5:3b"
    local_llm_timeout_seconds: float = 30.0
    embedding_model: str = "mxbai-embed-large"
    embedding_model_version: str = "latest"
    embedding_dimension: int = 1024
    embedding_timeout_seconds: float = 300.0
    semantic_match_min_score: float = 0.50
    semantic_match_min_margin: float = 0.05

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

