"""Extract structured vacancy details from a public Djinni job page.

Djinni's RSS feed does not expose the location or work format of a vacancy,
which makes the search-profile filters unreliable. The public job page already
publishes schema.org ``JobPosting`` JSON-LD, so this module reads only that
markup and a few visible markers. It never authenticates, never submits and
never bypasses a protected flow.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

import httpx


_LD_JSON_RE = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
_TAG_RE = re.compile(r"<[^>]+>")

# Djinni publishes a mix of ISO-3166 alpha-3 codes and localized country names.
_COUNTRY_ALIASES = {
    "ukr": "Ukraine",
    "ukraine": "Ukraine",
    "україна": "Ukraine",
    "pol": "Poland",
    "poland": "Poland",
    "польща": "Poland",
    "usa": "United States",
    "united states": "United States",
    "сша": "United States",
    "gbr": "United Kingdom",
    "united kingdom": "United Kingdom",
    "велика британія": "United Kingdom",
    "deu": "Germany",
    "germany": "Germany",
    "німеччина": "Germany",
    "cze": "Czech Republic",
    "czech republic": "Czech Republic",
    "чехія": "Czech Republic",
    "esp": "Spain",
    "spain": "Spain",
    "іспанія": "Spain",
    "fra": "France",
    "france": "France",
    "nld": "Netherlands",
    "netherlands": "Netherlands",
    "can": "Canada",
    "canada": "Canada",
    "isr": "Israel",
    "israel": "Israel",
    "are": "UAE",
    "uae": "UAE",
    "arm": "Armenia",
    "armenia": "Armenia",
    "geo": "Georgia",
    "georgia": "Georgia",
    "mda": "Moldova",
    "moldova": "Moldova",
    "rou": "Romania",
    "romania": "Romania",
    "bgr": "Bulgaria",
    "bulgaria": "Bulgaria",
    "svk": "Slovakia",
    "slovakia": "Slovakia",
    "hun": "Hungary",
    "hungary": "Hungary",
    "ltu": "Lithuania",
    "lithuania": "Lithuania",
    "lva": "Latvia",
    "latvia": "Latvia",
    "est": "Estonia",
    "estonia": "Estonia",
    "srb": "Serbia",
    "serbia": "Serbia",
    "tur": "Turkey",
    "turkey": "Turkey",
    "ind": "India",
    "india": "India",
    "aus": "Australia",
    "australia": "Australia",
    "sgp": "Singapore",
    "singapore": "Singapore",
    "che": "Switzerland",
    "switzerland": "Switzerland",
    "aut": "Austria",
    "austria": "Austria",
    "bel": "Belgium",
    "belgium": "Belgium",
    "dnk": "Denmark",
    "denmark": "Denmark",
    "fin": "Finland",
    "finland": "Finland",
    "nor": "Norway",
    "norway": "Norway",
    "swe": "Sweden",
    "sweden": "Sweden",
    "irl": "Ireland",
    "ireland": "Ireland",
    "prt": "Portugal",
    "portugal": "Portugal",
    "ita": "Italy",
    "italy": "Italy",
    "grc": "Greece",
    "greece": "Greece",
    "cyp": "Cyprus",
    "cyprus": "Cyprus",
    "mlt": "Malta",
    "malta": "Malta",
    "lux": "Luxembourg",
    "luxembourg": "Luxembourg",
}


@dataclass(frozen=True)
class DjinniJobDetails:
    location: str | None
    work_format: str | None
    title: str | None = None
    company_name: str | None = None
    description: str | None = None


def _clean(value: str | None) -> str | None:
    if not value:
        return None
    text = " ".join(value.split())
    return text or None


def _canonical_country(value: str | None) -> str | None:
    if not value:
        return None
    key = value.strip().casefold()
    if key in _COUNTRY_ALIASES:
        return _COUNTRY_ALIASES[key]
    # Keep an unknown but non-empty country readable instead of dropping it.
    return _clean(value)


def _iter_areas(payload: object) -> list[dict[str, object]]:
    if isinstance(payload, dict):
        return [payload]
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def _location_from_json_ld(data: dict[str, object]) -> str | None:
    places: list[str] = []
    for place in _iter_areas(data.get("jobLocation")):
        address = place.get("address")
        if not isinstance(address, dict):
            continue
        country = _canonical_country(str(address.get("addressCountry") or "") or None)
        if country and country not in places:
            places.append(country)
    if places:
        return ", ".join(places)
    regions: list[str] = []
    for requirement in _iter_areas(data.get("applicantLocationRequirements")):
        address = requirement.get("address")
        if not isinstance(address, dict):
            continue
        country = _canonical_country(str(address.get("addressCountry") or "") or None)
        region = _clean(str(address.get("addressRegion") or "") or None)
        value = country or region
        if value and value not in regions:
            regions.append(value)
    return ", ".join(regions) or None


def _work_format_from_json_ld(data: dict[str, object]) -> str | None:
    location_type = str(data.get("jobLocationType") or "").casefold()
    if "telecommute" in location_type:
        return "remote"
    return None


def _work_format_from_visible_text(text: str) -> str | None:
    folded = text.casefold()
    if "тільки віддалено" in folded or "only remote" in folded or "fully remote" in folded:
        return "remote"
    formats: list[str] = []
    if "віддален" in folded or "remote" in folded:
        formats.append("remote")
    if "гібрид" in folded or "hybrid" in folded:
        formats.append("hybrid")
    if "офіс" in folded or "office" in folded:
        formats.append("office")
    return ", ".join(formats) or None


def parse_job_details(html: str) -> DjinniJobDetails:
    """Parse a Djinni job page without touching any protected flow."""
    data: dict[str, object] | None = None
    for match in _LD_JSON_RE.finditer(html or ""):
        try:
            candidate = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        entries = candidate if isinstance(candidate, list) else [candidate]
        for entry in entries:
            if isinstance(entry, dict) and str(entry.get("@type") or "").casefold() == "jobposting":
                data = entry
                break
        if data is not None:
            break

    if data is None:
        return DjinniJobDetails(location=None, work_format=None)

    visible = " ".join(_TAG_RE.sub(" ", html or "").split())
    location = _location_from_json_ld(data)
    work_format = _work_format_from_json_ld(data) or _work_format_from_visible_text(visible)
    if work_format == "remote" and not location:
        # The page only says that the role is remote, not where the candidate
        # must be located. Record that as a worldwide remote vacancy.
        location = "Worldwide"
    organization = data.get("hiringOrganization")
    company_name = None
    if isinstance(organization, dict):
        company_name = _clean(str(organization.get("name") or "") or None)
    raw_description = str(data.get("description") or "")
    description = _clean(_TAG_RE.sub(" ", raw_description)) if raw_description else None
    return DjinniJobDetails(
        location=location,
        work_format=work_format,
        title=_clean(str(data.get("title") or "") or None),
        company_name=company_name,
        description=description,
    )


def fetch_job_details(url: str, *, timeout_seconds: float = 20.0) -> DjinniJobDetails:
    with httpx.Client(timeout=timeout_seconds, follow_redirects=True, headers={"User-Agent": "JobSearchAssistant/0.1"}) as client:
        response = client.get(url)
        response.raise_for_status()
        return parse_job_details(response.text)
