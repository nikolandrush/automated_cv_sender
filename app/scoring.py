from dataclasses import dataclass
import re

from app.models import CandidateFact, ResumeProfile, RoleProfile, SearchProfile, Vacancy
from app.normalization import normalize_text


TERM_RE = re.compile(r"\b(?:python|sql|postgresql|fastapi|docker|kubernetes|pytorch|tensorflow|langchain|langgraph|rag|nlp|llm|openai|qdrant|pgvector|aws|gcp|azure|kafka|airflow|pandas|numpy|scikit-learn|transformers)\b", re.I)
REQUIRED_RE = re.compile(r"(?:required|must have|must|обов'язково|обов’язково|вимоги|requirements?)", re.I)


@dataclass(frozen=True)
class VacancyScore:
    score: int
    eligible: bool
    matched_terms: list[str]
    missing_required_terms: list[str]
    missing_terms: list[str]
    matched_profiles: list[str]
    evidence_fact_ids: list[int]
    rationale: str

    def as_dict(self) -> dict[str, object]:
        return self.__dict__.copy()


def _terms(text: str) -> set[str]:
    return {normalize_text(match.group(0)) for match in TERM_RE.finditer(text or "")}


def score_vacancy(vacancy: Vacancy, role_profiles: list[RoleProfile], resume_profiles: list[ResumeProfile], confirmed_facts: list[CandidateFact]) -> VacancyScore:
    description = vacancy.description or ""
    required = _terms(description) if REQUIRED_RE.search(description) else set()
    all_terms = _terms(f"{vacancy.role_title} {description}")
    evidence = " ".join([profile.markdown_content for profile in resume_profiles] + [fact.fact for fact in confirmed_facts])
    evidence_terms = _terms(evidence)
    matched = sorted(all_terms & evidence_terms)
    missing = sorted(all_terms - evidence_terms)
    missing_required = sorted(required - evidence_terms)
    title = normalize_text(vacancy.role_title)
    matched_profiles: list[str] = []
    for role in role_profiles:
        names = [role.canonical_title, *(role.aliases or [])]
        if any(normalize_text(name) in title or title in normalize_text(name) for name in names):
            matched_profiles.append(role.canonical_title)
    direction_score = 25 if matched_profiles else 0
    skill_score = round(55 * len(matched) / max(1, len(all_terms))) if all_terms else 0
    completeness_score = 20 if not missing_required else max(0, 20 - 10 * len(missing_required))
    score = min(100, direction_score + skill_score + completeness_score)
    eligible = bool(matched_profiles) and not missing_required and score >= 55
    rationale = "eligible: confirmed evidence covers the required terms and a RoleProfile" if eligible else "not eligible for autonomous submission: missing required evidence or professional direction match"
    return VacancyScore(score, eligible, matched, missing_required, missing, matched_profiles, [fact.id for fact in confirmed_facts if _terms(fact.fact) & set(matched)], rationale)


def matches_search_profile(vacancy: Vacancy, profile: SearchProfile) -> bool:
    """Apply explicit user filters before an application can be prepared.

    Structured location and work format are included because some sources keep
    them outside the free-text description.
    """
    structured = " ".join(
        filter(
            None,
            (
                getattr(vacancy, "location", None),
                getattr(vacancy, "work_format", None),
            ),
        )
    )
    text = normalize_text(f"{vacancy.role_title} {vacancy.description or ''} {structured}")
    include = [normalize_text(item) for item in (profile.include_keywords or []) if normalize_text(item)]
    exclude = [normalize_text(item) for item in (profile.exclude_keywords or []) if normalize_text(item)]
    locations = [normalize_text(item) for item in (profile.location_keywords or []) if normalize_text(item)]
    formats = [normalize_text(item) for item in (profile.work_formats or []) if normalize_text(item)]
    if include and not any(item in text for item in include):
        return False
    if exclude:
        # Exclusion terms describe the role or the company, not incidental
        # mentions deep in the description (for example "support from technical
        # leads"). Matching the whole description produced false negatives.
        company = getattr(vacancy, "company", None)
        company_name = normalize_text(getattr(company, "name", "") or "")
        role_text = normalize_text(f"{vacancy.role_title} {company_name}")
        if any(item in role_text for item in exclude):
            return False
    if locations and not any(item in text for item in locations):
        return False
    vacancy_format = normalize_text(vacancy.work_format or "")
    if formats and vacancy_format and not any(item in vacancy_format for item in formats):
        return False
    return True

