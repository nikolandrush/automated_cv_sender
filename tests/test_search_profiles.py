from types import SimpleNamespace

from app.scoring import matches_search_profile


def test_search_profile_requires_include_and_rejects_excluded_terms() -> None:
    profile = SimpleNamespace(include_keywords=["rag", "llm"], exclude_keywords=["casino"], location_keywords=[], work_formats=[])
    assert matches_search_profile(SimpleNamespace(role_title="RAG Engineer", description="Build LLM retrieval systems", work_format=None), profile)
    assert not matches_search_profile(SimpleNamespace(role_title="Casino Support Engineer", description="Build LLM retrieval systems", work_format=None), profile)
    assert not matches_search_profile(SimpleNamespace(role_title="Python Engineer", description="Backend APIs", work_format=None), profile)


def test_exclusion_does_not_fire_on_incidental_description_mentions() -> None:
    profile = SimpleNamespace(include_keywords=["ai"], exclude_keywords=["support"], location_keywords=[], work_formats=[])
    vacancy = SimpleNamespace(
        role_title="Senior AI Engineer",
        description="Ship AI features with support from technical leads and supporting documentation.",
        location="Ukraine",
        work_format="remote",
    )
    assert matches_search_profile(vacancy, profile)


def test_short_keywords_do_not_match_inside_unrelated_words() -> None:
    profile = SimpleNamespace(include_keywords=["rag"], exclude_keywords=[], location_keywords=[], work_formats=[])
    unrelated = SimpleNamespace(role_title="Accountant", description="Average storage reporting", location=None, work_format=None)
    relevant = SimpleNamespace(role_title="RAG Engineer", description="Build retrieval systems", location=None, work_format=None)
    assert not matches_search_profile(unrelated, profile)
    assert matches_search_profile(relevant, profile)



def test_search_profile_uses_structured_location_and_work_format() -> None:
    profile = SimpleNamespace(include_keywords=["ai"], exclude_keywords=[], location_keywords=["remote", "ukraine"], work_formats=["remote"])
    without_details = SimpleNamespace(role_title="AI Engineer", description="Build applied AI systems", location=None, work_format=None)
    ukraine_remote = SimpleNamespace(role_title="AI Engineer", description="Build applied AI systems", location="Ukraine", work_format="remote")
    assert not matches_search_profile(without_details, profile)
    assert matches_search_profile(ukraine_remote, profile)

