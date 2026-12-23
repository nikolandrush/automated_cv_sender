from types import SimpleNamespace

from app.normalization import role_similarity, roles_compatible
from app.scoring import is_junior_only_title, score_vacancy


def test_role_compatibility_rejects_high_character_similarity_without_shared_meaning() -> None:
    assert role_similarity("AI Engineer", "QA Engineer") >= 0.88
    assert not roles_compatible("AI Engineer", "QA Engineer")
    assert role_similarity("Senior Java Engineer", "Senior AI Engineer") >= 0.88
    assert not roles_compatible("Senior Java Engineer", "Senior AI Engineer")


def test_role_compatibility_accepts_real_title_variants() -> None:
    assert roles_compatible("Senior AI/ML Engineer", "Senior AI ML Engineer II")
    assert roles_compatible("AI Data Engineer", "Data Engineer")


def test_scoring_uses_only_confirmed_evidence_and_blocks_missing_required_term() -> None:
    vacancy = SimpleNamespace(role_title="AI Engineer", description="Required Python, PostgreSQL, and Kubernetes")
    roles = [SimpleNamespace(canonical_title="AI Engineer", aliases=[], enabled=True)]
    resumes = [SimpleNamespace(markdown_content="Verified Python experience")]
    facts = [SimpleNamespace(id=4, fact="PostgreSQL experience", confirmed=True)]
    result = score_vacancy(vacancy, roles, resumes, facts)
    assert result.score > 0
    assert "python" in result.matched_terms
    assert "postgresql" in result.matched_terms
    assert not result.eligible
    assert "kubernetes" in result.missing_required_terms


def test_scoring_rejects_unknown_professional_direction() -> None:
    vacancy = SimpleNamespace(role_title="Commercial Pilot", description="Python")
    roles = [SimpleNamespace(canonical_title="AI Engineer", aliases=[], enabled=True)]
    result = score_vacancy(vacancy, roles, [], [])
    assert not result.eligible
    assert result.matched_profiles == []


def test_scoring_matches_direction_from_description_when_title_does_not_mention_it() -> None:
    vacancy = SimpleNamespace(
        role_title="Backend Developer",
        description="Required Python. You will build our Generative AI product end to end.",
    )
    roles = [SimpleNamespace(canonical_title="Generative AI", aliases=["AI Engineer"], enabled=True)]
    resumes = [SimpleNamespace(markdown_content="Python and Generative AI experience")]
    result = score_vacancy(vacancy, roles, resumes, [])
    assert result.matched_profiles == ["Generative AI"]
    assert result.eligible


def test_generic_alias_mentioned_in_description_does_not_create_a_direction_match() -> None:
    """A generic alias such as "AI-Powered" or "AI Agents" is meant to catch a

    title spelling variant, not to keyword-spot an unrelated job's buzzwords.
    An SEO/marketing role that merely mentions working with "AI-powered"
    tools in its description must not be treated as an AI Engineer match.
    """
    vacancy = SimpleNamespace(
        role_title="Senior SEO Specialist",
        description="You will use AI-powered tools and AI agents to speed up our SEO workflows.",
    )
    roles = [SimpleNamespace(canonical_title="Applied AI Engineer", aliases=["AI-Powered", "AI Agent", "AI Agents"], enabled=True)]
    result = score_vacancy(vacancy, roles, [], [])
    assert result.matched_profiles == []
    assert not result.eligible


def test_preferred_clause_is_not_a_hard_requirement() -> None:
    vacancy = SimpleNamespace(
        role_title="Machine Learning Engineer",
        description="Required skills: Python and AWS. Backend knowledge preferred (Kubernetes, Docker).",
    )
    roles = [SimpleNamespace(canonical_title="Machine Learning Engineer", aliases=[], enabled=True)]
    resumes = [SimpleNamespace(markdown_content="Python and AWS experience")]
    result = score_vacancy(vacancy, roles, resumes, [])
    assert "kubernetes" not in result.missing_required_terms
    assert result.eligible


def test_required_csharp_is_detected_beyond_normalization() -> None:
    vacancy = SimpleNamespace(
        role_title="Senior AI Engineer",
        description="Requirements: strong Python and practical C# / .NET experience.",
    )
    roles = [SimpleNamespace(canonical_title="Applied AI Engineer", aliases=["AI Engineer"], enabled=True)]
    resumes = [SimpleNamespace(markdown_content="Python, LLM and RAG experience")]
    result = score_vacancy(vacancy, roles, resumes, [])
    assert "c#" in result.missing_required_terms
    assert ".net" in result.missing_required_terms
    assert not result.eligible


def test_plural_and_singular_technical_terms_are_equivalent() -> None:
    vacancy = SimpleNamespace(
        role_title="AI Agent Engineer",
        description="Requirements: Python, LLM and agents.",
    )
    roles = [SimpleNamespace(canonical_title="Agentic AI Engineer", aliases=["AI Agent Engineer"], enabled=True)]
    resumes = [SimpleNamespace(markdown_content="Python, LLM and agent experience")]
    result = score_vacancy(vacancy, roles, resumes, [])
    assert "agents" not in result.missing_required_terms
    assert result.eligible


def test_reworded_alias_matches_when_every_word_appears_in_the_title() -> None:
    """A title can reorder or split an alias's words instead of repeating the
    exact phrase ("Senior Software Engineer (Data Platform)" for the "Data
    Platform Engineer" alias). All of the alias's non-generic words showing
    up somewhere in the title is still a real, specific title match."""
    vacancy = SimpleNamespace(role_title="Senior Software Engineer (Data Platform)", description="Build our data pipelines.")
    roles = [SimpleNamespace(canonical_title="Data Engineer", aliases=["Data Platform Engineer"], enabled=True)]
    result = score_vacancy(vacancy, roles, [], [])
    assert result.matched_profiles == ["Data Engineer"]


def test_ai_acronym_with_engineering_noun_in_title_matches_applied_ai_engineer() -> None:
    """"Software Engineer - AI" and "Founding Engineer (AI + Backend)" never
    repeat the alias phrase "AI Engineer", but the bare acronym next to a
    generic engineering noun in the TITLE (never the description) is still a
    deliberate, specific signal, unlike scanning a whole description for the
    word "AI" on its own."""
    vacancy = SimpleNamespace(role_title="Software Engineer - AI", description="Ship product features end to end.")
    roles = [SimpleNamespace(canonical_title="Applied AI Engineer", aliases=["AI Engineer"], enabled=True)]
    result = score_vacancy(vacancy, roles, [], [])
    assert result.matched_profiles == ["Applied AI Engineer"]


def test_ai_acronym_without_engineering_noun_does_not_match() -> None:
    """The acronym+noun shortcut requires both parts in the title; a title
    that only mentions "AI" without a generic engineering noun must still
    fall through to the ordinary (stricter) checks."""
    vacancy = SimpleNamespace(role_title="AI Growth Lead", description="Own our AI go-to-market strategy.")
    roles = [SimpleNamespace(canonical_title="Applied AI Engineer", aliases=["AI Engineer"], enabled=True)]
    result = score_vacancy(vacancy, roles, [], [])
    assert result.matched_profiles == []


def test_ai_acronym_signal_does_not_match_a_qa_automation_title() -> None:
    """"Senior Automation QA Engineer (Playwright, TypeScript, AI)" mentions
    "AI" only as a nice-to-have tool next to "Engineer", but the title is
    about QA test automation, not AI/ML work. The acronym+noun shortcut must
    not fire when the title names a disqualifying job family like QA."""
    vacancy = SimpleNamespace(role_title="Senior Automation QA Engineer (Playwright, TypeScript, AI)", description="Write Playwright test suites in TypeScript.")
    roles = [SimpleNamespace(canonical_title="Applied AI Engineer", aliases=["AI Engineer"], enabled=True), SimpleNamespace(canonical_title="AI/ML Engineer", aliases=[], enabled=True)]
    result = score_vacancy(vacancy, roles, [], [])
    assert result.matched_profiles == []


def test_is_junior_only_title_flags_pure_junior_titles() -> None:
    assert is_junior_only_title("Junior Data Engineer") is True
    assert is_junior_only_title("Strong Junior Machine Learning Engineer") is True
    assert is_junior_only_title("Trainee / Junior Computer Vision Engineer") is True


def test_is_junior_only_title_allows_dual_level_titles() -> None:
    """A dual-level title ("Junior/Middle") is not auto-submission-blocked:
    the user only asked to stop auto-submitting pure-Junior vacancies."""
    assert is_junior_only_title("Junior/Middle AI Engineer") is False
    assert is_junior_only_title("AI Backend Developer (strong Junior / Middle)") is False
    assert is_junior_only_title("Senior AI Engineer") is False
    assert is_junior_only_title("Machine Learning Engineer") is False
