from types import SimpleNamespace

from app.scoring import score_vacancy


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
