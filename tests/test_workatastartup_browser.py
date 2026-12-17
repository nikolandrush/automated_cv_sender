from app.sources.workatastartup_browser import (
    _job_location,
    _listing_url,
    _parse_updated_at,
    build_postings_from_api_payloads,
    WorkAtStartupBrowserConfig,
)


COMPANY_FIXTURE = {
    "id": 1,
    "name": "Acme AI",
    "batch": "W24",
    "team_size": 10,
    "one_liner": "Building agentic AI",
    "waas_stage_label": "Seed",
    "pretty_location": "San Francisco",
    "jobs": [
        {
            "id": 111,
            "title": "Founding AI Engineer",
            "description": "Build agents.",
            "show_path": "https://www.workatastartup.com/jobs/111",
            "pretty_location_or_remote": "Remote",
            "remote": "only",
            "pretty_updated_at": "12/10/2026",
        },
        {
            # Not in the matched set: must be dropped even though the
            # company matched the search (companies/fetch returns every job).
            "id": 222,
            "title": "Account Executive",
            "description": "Close deals.",
            "show_path": "https://www.workatastartup.com/jobs/222",
        },
    ],
}

NO_STAGE_COMPANY_FIXTURE = {
    "id": 2,
    "name": "Stealth Co",
    "jobs": [
        {
            "id": 333,
            "title": "Founding Engineer",
            "description": "Stealth role.",
            "show_path": "https://www.workatastartup.com/jobs/333",
            "pretty_location_or_remote": "Remote",
            "remote": "only",
        },
    ],
}


def test_build_postings_keeps_only_matched_job_ids() -> None:
    result = build_postings_from_api_payloads(
        matched_job_ids={"111"},
        companies_by_id={1: COMPANY_FIXTURE},
    )
    assert result.jobs_matched == 1
    posting = result.postings[0]
    assert posting.platform == "workatastartup"
    assert posting.company_name == "Acme AI"
    assert posting.role_title == "Founding AI Engineer"
    assert posting.posting_url == "https://www.workatastartup.com/jobs/111"
    assert posting.external_job_id == "111"
    assert posting.location == "Remote"
    assert posting.posted_at is not None and posting.posted_at.year == 2026
    assert "Stage: Seed" in posting.description
    assert "YC batch: W24" in posting.description


def test_build_postings_notes_undisclosed_funding_stage() -> None:
    result = build_postings_from_api_payloads(
        matched_job_ids={"333"},
        companies_by_id={2: NO_STAGE_COMPANY_FIXTURE},
    )
    assert result.jobs_matched == 1
    assert "Stage: Funding stage not disclosed" in result.postings[0].description


def test_build_postings_drops_jobs_that_are_not_fully_remote() -> None:
    """The candidate is Ukraine-based and only works fully remote: a hybrid or
    onsite listing (or one with geo-restricted remote) is useless to them even
    when the site's own search returned it, so it must never become a posting."""
    hybrid_company = {
        "id": 3,
        "name": "Hybrid Co",
        "jobs": [
            {
                "id": 444,
                "title": "Engineer",
                "description": "Office required some days.",
                "show_path": "https://www.workatastartup.com/jobs/444",
                "remote": "yes",
            }
        ],
    }
    result = build_postings_from_api_payloads(
        matched_job_ids={"444"},
        companies_by_id={3: hybrid_company},
    )
    assert result.jobs_matched == 0
    assert result.postings == []


def test_build_postings_drops_remote_only_jobs_restricted_to_one_country() -> None:
    """``remote: "only"`` means "no office", not "open to any country": the
    site still lists which countries can work it, e.g. "IN / Remote (IN)"
    for a role that is remote but based in India. That is just as unusable
    for a Ukraine-based candidate as a hybrid role."""
    india_only_company = {
        "id": 4,
        "name": "India Remote Co",
        "jobs": [
            {
                "id": 555,
                "title": "Engineer",
                "description": "Remote, based in India.",
                "show_path": "https://www.workatastartup.com/jobs/555",
                "pretty_location_or_remote": "IN / Remote (IN)",
                "remote": "only",
            }
        ],
    }
    result = build_postings_from_api_payloads(
        matched_job_ids={"555"},
        companies_by_id={4: india_only_company},
    )
    assert result.jobs_matched == 0
    assert result.postings == []


def test_build_postings_keeps_remote_only_jobs_with_no_country_restriction() -> None:
    worldwide_company = {
        "id": 5,
        "name": "Worldwide Remote Co",
        "jobs": [
            {
                "id": 666,
                "title": "Engineer",
                "description": "Remote, anywhere.",
                "show_path": "https://www.workatastartup.com/jobs/666",
                "pretty_location_or_remote": "Remote",
                "remote": "only",
            }
        ],
    }
    result = build_postings_from_api_payloads(
        matched_job_ids={"666"},
        companies_by_id={5: worldwide_company},
    )
    assert result.jobs_matched == 1


def test_job_location_is_truncated_to_column_width() -> None:
    long_location = ", ".join([f"City {i}, Country {i}" for i in range(30)])
    job = {"pretty_location_or_remote": long_location}
    location = _job_location(job, {})
    assert location is not None
    assert len(location) <= 255


def test_parse_updated_at_handles_mm_dd_yyyy_and_invalid_values() -> None:
    assert _parse_updated_at("12/10/2026") is not None
    assert _parse_updated_at(None) is None
    assert _parse_updated_at("not a date") is None


def test_listing_url_includes_stage_filter_and_omits_industry_restriction() -> None:
    url = _listing_url(WorkAtStartupBrowserConfig())
    assert "role=eng" in url
    assert "role_type=ai" in url
    assert "industry=any" in url
    assert "usVisaNotRequired=true" in url
    for stage in ("seed", "series_a", "growth", "scale"):
        assert f"companyStage={stage}" in url
