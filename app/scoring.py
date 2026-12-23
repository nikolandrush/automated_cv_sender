from dataclasses import dataclass

from app.models import CandidateFact, ResumeProfile, RoleProfile, SearchProfile, Vacancy
from app.normalization import contains_term, normalize_text, role_terms
from app.requirements import extract_required_terms, extract_terms

# A short, unambiguous AI/ML acronym next to a generic engineering noun in
# the TITLE ("Software Engineer - AI", "Founding Engineer (AI + Backend)") is
# a deliberate, specific signal — unlike scanning the whole description for
# the bare word "AI" (the 2026-12 bug), a title is short enough that this
# combination is never a coincidental mention. Each acronym maps only to the
# role profile(s) it actually identifies, not to every AI-adjacent profile.
_GENERIC_ENGINEERING_NOUNS = {"engineer", "developer", "programmer"}
_TITLE_SIGNAL_TO_ROLES = {
    "ai": {"Applied AI Engineer", "AI/ML Engineer"},
    "ml": {"Machine Learning Engineer", "AI/ML Engineer"},
    "llm": {"LLM Engineer"},
    "rag": {"RAG Engineer"},
    "genai": {"Generative AI Engineer"},
    "nlp": {"Applied AI Engineer"},
}
# A title can carry one of these job-family nouns alongside a stray "AI"
# mention ("Senior Automation QA Engineer (Playwright, TypeScript, AI)") —
# the signal fallback above is meant for titles that are otherwise generic
# ("Software Engineer - AI"), not for a different, unrelated specialty that
# merely name-drops AI as a tool or nice-to-have. A title naming one of
# these disqualifies the signal fallback regardless of which signal fired.
_TITLE_SIGNAL_DISQUALIFIERS = {"qa", "quality", "test", "tester", "testing", "sdet", "automation"}

# A vacancy titled for a dual level ("Junior/Middle", "Strong Junior / Middle")
# is still worth applying to automatically — the user only asked to stop
# auto-submitting pure-Junior vacancies, not Junior-or-above ones. The draft
# is still created either way for manual review; this only affects whether
# it can be auto-submitted.
_JUNIOR_ONLY_TERMS = {"junior", "trainee", "intern"}
_NOT_JUNIOR_ONLY_TERMS = {"middle", "mid", "senior", "staff", "principal", "lead", "head", "chief"}


def is_junior_only_title(title: str) -> bool:
    words = set(normalize_text(title or "").split())
    return bool(words & _JUNIOR_ONLY_TERMS) and not bool(words & _NOT_JUNIOR_ONLY_TERMS)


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


def _vacancy_matches_role(title: str, text: str, canonical_title: str, aliases: list[str]) -> bool:
    # The canonical role name is specific enough ("Data Engineer", "Agentic AI
    # Engineer") that finding it anywhere in the title or the description is a
    # real direction match, even when the title itself doesn't say it.
    canonical = normalize_text(canonical_title)
    if canonical and contains_term(text, canonical):
        return True
    for name in [canonical_title, *aliases]:
        candidate = normalize_text(name)
        if not candidate:
            continue
        # Allow a shorter vacancy title to match a longer canonical role name
        # ("AI Engineer" vs "Applied AI Engineer"), but never let a one-word
        # title match every role that merely contains that word.
        if len(title.split()) >= 2 and contains_term(candidate, title):
            return True
    # Aliases exist to catch title spelling variants ("ML Engineer", "AI/ML
    # Engineer"), not to keyword-spot the whole description: generic
    # marketing phrases used as aliases ("AI-Powered", "AI Agents", "Agentic
    # AI") otherwise matched almost any vacancy that casually mentions AI,
    # turning unrelated roles (QA, SEO, marketing, business analyst...) into
    # "AI Engineer" matches. Only the title is scanned for an alias.
    title_words = set(normalize_text(title).split())
    for alias in aliases:
        candidate = normalize_text(alias)
        if candidate and contains_term(title, candidate):
            return True
        # A natural rewording ("Software Engineer, Data Platform" for "Data
        # Platform Engineer") splits or reorders the alias's words instead
        # of repeating the exact phrase. Requiring every one of the alias's
        # non-generic words to appear somewhere in the title (title only,
        # never the description) catches that: a two-word anchor like "data
        # platform" is specific enough that it won't turn up by coincidence,
        # unlike a bare single buzzword.
        alias_words = role_terms(alias)
        if len(alias_words) >= 2 and alias_words <= title_words:
            return True
    if title_words & _GENERIC_ENGINEERING_NOUNS and not title_words & _TITLE_SIGNAL_DISQUALIFIERS:
        for signal, roles in _TITLE_SIGNAL_TO_ROLES.items():
            if signal in title_words and canonical_title in roles:
                return True
    return False


def score_vacancy(vacancy: Vacancy, role_profiles: list[RoleProfile], resume_profiles: list[ResumeProfile], confirmed_facts: list[CandidateFact]) -> VacancyScore:
    description = vacancy.description or ""
    required = extract_required_terms(description)
    all_terms = extract_terms(f"{vacancy.role_title} {description}")
    evidence = " ".join([profile.markdown_content for profile in resume_profiles] + [fact.fact for fact in confirmed_facts])
    evidence_terms = extract_terms(evidence)
    matched = sorted(all_terms & evidence_terms)
    missing = sorted(all_terms - evidence_terms)
    missing_required = sorted(required - evidence_terms)
    title = normalize_text(vacancy.role_title)
    title_and_description = normalize_text(f"{vacancy.role_title} {description}")
    matched_profiles: list[str] = []
    for role in role_profiles:
        if _vacancy_matches_role(title, title_and_description, role.canonical_title, role.aliases or []):
            matched_profiles.append(role.canonical_title)
    direction_score = 25 if matched_profiles else 0
    skill_score = round(55 * len(matched) / max(1, len(all_terms))) if all_terms else 0
    completeness_score = 20 if not missing_required else max(0, 20 - 10 * len(missing_required))
    score = min(100, direction_score + skill_score + completeness_score)
    eligible = bool(matched_profiles) and not missing_required and score >= 55
    rationale = "eligible: confirmed evidence covers the required terms and a RoleProfile" if eligible else "not eligible for autonomous submission: missing required evidence or professional direction match"
    return VacancyScore(score, eligible, matched, missing_required, missing, matched_profiles, [fact.id for fact in confirmed_facts if extract_terms(fact.fact) & set(matched)], rationale)


def matches_search_profile(vacancy: Vacancy, profile: SearchProfile) -> bool:
    """Apply explicit user filters before an application can be prepared.

    Structured location and work format are included because some sources keep
    them outside the free-text description. Keyword checks use whole words so
    that short terms such as ``rag`` no longer match ``average`` or ``storage``.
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
    if include and not any(contains_term(text, item) for item in include):
        return False
    if exclude:
        # Exclusion terms describe the role or the company, not incidental
        # mentions deep in the description (for example "support from technical
        # leads"). Matching the whole description produced false negatives.
        company = getattr(vacancy, "company", None)
        company_name = normalize_text(getattr(company, "name", "") or "")
        role_text = normalize_text(f"{vacancy.role_title} {company_name}")
        if any(contains_term(role_text, item) for item in exclude):
            return False
    if locations and not any(contains_term(text, item) for item in locations):
        return False
    vacancy_format = normalize_text(vacancy.work_format or "")
    if formats and vacancy_format and not any(item in vacancy_format for item in formats):
        return False
    return True
