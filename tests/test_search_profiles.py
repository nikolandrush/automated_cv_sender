from types import SimpleNamespace

from app.scoring import matches_search_profile


def test_search_profile_requires_include_and_rejects_excluded_terms() -> None:
    profile = SimpleNamespace(include_keywords=["rag", "llm"], exclude_keywords=["casino"], location_keywords=[], work_formats=[])
    assert matches_search_profile(SimpleNamespace(role_title="RAG Engineer", description="Build LLM retrieval systems", work_format=None), profile)
    assert not matches_search_profile(SimpleNamespace(role_title="RAG Engineer", description="Casino support platform", work_format=None), profile)
    assert not matches_search_profile(SimpleNamespace(role_title="Python Engineer", description="Backend APIs", work_format=None), profile)
