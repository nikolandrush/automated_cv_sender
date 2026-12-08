from types import SimpleNamespace

import pytest

from app.semantic_matching import (
    EmbeddingMetadata,
    OllamaEmbeddingProvider,
    candidate_evidence_terms,
    cosine_similarity,
    extract_requirements,
    resume_chunks,
)


def test_cosine_similarity_is_normalized() -> None:
    assert cosine_similarity([1.0, 0.0], [2.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_contextual_chunks_preserve_section_type_and_source() -> None:
    profile = SimpleNamespace(id=7, markdown_content="# Name\n\n## Profile\n\nRAG engineer\n\n### Technical skills\n\nPython, PostgreSQL")
    chunks = resume_chunks(profile)
    assert chunks[0].chunk_type == "summary"
    assert chunks[0].source == "resume:7:profile"
    assert any(chunk.chunk_type == "technology" for chunk in chunks)


def test_required_terms_are_structurally_extracted() -> None:
    vacancy = SimpleNamespace(id=1, role_title="AI Engineer", description="Required qualifications\nPython and PostgreSQL\nNice to have\nKubernetes")
    requirements = extract_requirements(vacancy)
    assert requirements["required_terms"] == ["postgresql", "python"]
    assert "kubernetes" in requirements["all_terms"]


def test_preferred_clause_does_not_become_required() -> None:
    vacancy = SimpleNamespace(
        id=2,
        role_title="AI / Machine Learning Engineer",
        description="Required skills: Proficiency in Python and AWS. Backend knowledge preferred (Kubernetes, Docker).",
    )
    requirements = extract_requirements(vacancy)
    assert "python" in requirements["required_terms"]
    assert "aws" in requirements["required_terms"]
    assert "kubernetes" not in requirements["required_terms"]
    assert "docker" not in requirements["required_terms"]


def test_embedding_model_metadata_is_explicit() -> None:
    provider = OllamaEmbeddingProvider(model="mxbai-embed-large", version="v1", dimension=1024)
    assert provider.metadata == EmbeddingMetadata("mxbai-embed-large", "v1", 1024)


def test_candidate_evidence_terms_union_across_all_cvs_and_confirmed_facts() -> None:
    profiles = [
        SimpleNamespace(markdown_content="Python and LLM experience"),
        SimpleNamespace(markdown_content="RAG retrieval and vector search"),
    ]
    facts = [
        SimpleNamespace(fact="Kubernetes production deployment", confirmed=True),
        SimpleNamespace(fact="Unconfirmed Kafka claim", confirmed=False),
    ]
    terms = candidate_evidence_terms(profiles, facts)
    assert {"python", "llm", "rag", "retrieval", "search", "kubernetes"} <= terms
    assert "kafka" not in terms
