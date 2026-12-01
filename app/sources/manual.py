import json

from app.sources.base import ParsedPosting


def parse_json_posting(payload: str, source_url: str) -> ParsedPosting:
    data = json.loads(payload)
    return ParsedPosting(
        platform=data["platform"],
        company_name=data["company_name"],
        role_title=data["role_title"],
        posting_url=data.get("posting_url") or source_url or None,
        external_job_id=data.get("external_job_id"),
        application_url=data.get("application_url"),
        raw_title=data.get("raw_title", data["role_title"]),
        description=data.get("description"),
        location=data.get("location"),
        work_format=data.get("work_format"),
    )

