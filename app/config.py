from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    app_name: str = "Job Search Assistant"
    debug: bool = False
    otel_enabled: bool = False
    otel_service_name: str = "job-search-assistant"
    interview_min_prep_hours: int = 10
    interview_same_topic_gap_minutes: int = 10
    interview_different_topic_gap_hours: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

