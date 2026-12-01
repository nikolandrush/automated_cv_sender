from types import SimpleNamespace

from app.resume_generator import AdaptedResumeProvider, DraftResumeProvider


def test_draft_provider_preserves_source_content() -> None:
    profile = SimpleNamespace(markdown_content="# Verified CV")
    result = DraftResumeProvider().generate(profile)
    assert result.content == "# Verified CV"
    assert result.generation_method == "draft_copy"


def test_adapted_provider_reports_matches_and_gaps_without_inventing_claims() -> None:
    profile = SimpleNamespace(markdown_content="Python, PostgreSQL and FastAPI")
    vacancy = SimpleNamespace(id=7, role_title="AI Engineer", description="Python, PostgreSQL, Kubernetes and PyTorch")
    result = AdaptedResumeProvider().generate(profile, vacancy, [])
    assert "python" in result.gap_analysis["matches"]
    assert "postgresql" in result.gap_analysis["matches"]
    assert "kubernetes" not in result.gap_analysis["matches"]
    assert result.gap_analysis["unsupported_claims_added"] == []
    assert "kubernetes" not in result.content.casefold()

