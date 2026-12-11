import json

from app.sources.djinni_details import parse_job_details


def _page(payload: dict) -> str:
    return f'<html><body><script type="application/ld+json">{json.dumps(payload)}</script></body></html>'


def test_parses_country_and_remote_work_format() -> None:
    details = parse_job_details(
        _page(
            {
                "@type": "JobPosting",
                "jobLocation": [
                    {"@type": "Place", "address": {"addressCountry": "Україна"}},
                    {"@type": "Place", "address": {"addressCountry": "Польща"}},
                ],
                "jobLocationType": "TELECOMMUTE",
            }
        )
    )
    assert details.location == "Ukraine, Poland"
    assert details.work_format == "remote"


def test_parses_region_only_requirement() -> None:
    details = parse_job_details(
        _page(
            {
                "@type": "JobPosting",
                "applicantLocationRequirements": [
                    {"@type": "AdministrativeArea", "address": {"addressRegion": "Europe"}}
                ],
            }
        )
    )
    assert details.location == "Europe"
    assert details.work_format is None


def test_remote_without_location_becomes_worldwide() -> None:
    details = parse_job_details(_page({"@type": "JobPosting", "jobLocationType": "TELECOMMUTE"}))
    assert details.location == "Worldwide"
    assert details.work_format == "remote"


def test_missing_json_ld_returns_unknown_details() -> None:
    details = parse_job_details("<html><body>No structured data here</body></html>")
    assert details.location is None
    assert details.work_format is None


def test_parses_company_title_and_description_from_json_ld() -> None:
    details = parse_job_details(
        _page(
            {
                "@type": "JobPosting",
                "title": "AI Engineer",
                "hiringOrganization": {"@type": "Organization", "name": "WEBXLOO"},
                "description": "<p>Build <b>AI</b> workflows with PHP.</p>",
                "jobLocationType": "TELECOMMUTE",
            }
        )
    )
    assert details.title == "AI Engineer"
    assert details.company_name == "WEBXLOO"
    assert details.description == "Build AI workflows with PHP."


def test_visible_text_can_support_several_work_formats() -> None:
    html = (
        '<html><body><script type="application/ld+json">'
        '{"@type": "JobPosting", "jobLocation": [{"address": {"addressCountry": "UKR"}}]}'
        "</script><p>Офіс, Віддалена робота, Гібридний формат роботи</p></body></html>"
    )
    details = parse_job_details(html)
    assert details.location == "Ukraine"
    assert details.work_format == "remote, hybrid, office"

