from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class ParsedPosting:
    platform: str
    company_name: str
    role_title: str
    posting_url: str | None
    external_job_id: str | None = None
    application_url: str | None = None
    raw_title: str | None = None
    description: str | None = None
    location: str | None = None
    work_format: str | None = None
    posted_at: datetime | None = None


class SourceAdapter(Protocol):
    platform: str

    def parse(self, payload: str, source_url: str) -> ParsedPosting:
        """Parse a source payload into a platform-independent posting."""

