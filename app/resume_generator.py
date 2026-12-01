from dataclasses import dataclass
from typing import Protocol

from app.models import CandidateFact, ResumeProfile, Vacancy


@dataclass(frozen=True)
class ResumeGenerationResult:
    content: str
    generation_method: str
    gap_analysis: dict
    used_fact_ids: list[int]


class ResumeProvider(Protocol):
    name: str

    def generate(self, profile: ResumeProfile, vacancy: Vacancy | None = None, facts: list[CandidateFact] | None = None) -> ResumeGenerationResult:
        """Generate a resume without inventing facts."""


class DraftResumeProvider:
    name = "draft_copy"

    def generate(self, profile: ResumeProfile, vacancy: Vacancy | None = None, facts: list[CandidateFact] | None = None) -> ResumeGenerationResult:
        gaps = {"missing_requirements": [], "unsupported_claims_added": []}
        content = profile.markdown_content
        if vacancy is not None:
            content = f"<!-- Adapted for vacancy {vacancy.id}: {vacancy.role_title} -->\n\n{content}"
            gaps["vacancy_context"] = {"role_title": vacancy.role_title, "company_id": vacancy.company_id}
        return ResumeGenerationResult(content=content, generation_method=self.name, gap_analysis=gaps, used_fact_ids=[])


class AdaptedResumeProvider:
    name = "evidence_adapted"
    supported_terms = (
        "python", "sql", "postgresql", "fastapi", "langgraph", "langchain", "llamaindex", "openai", "ollama",
        "qwen", "rag", "nlp", "embeddings", "qdrant", "pgvector", "weaviate", "neo4j", "scikit-learn",
        "tensorflow", "keras", "pytorch", "transformers", "spacy", "pandas", "numpy", "docker", "git",
    )

    def generate(self, profile: ResumeProfile, vacancy: Vacancy | None = None, facts: list[CandidateFact] | None = None) -> ResumeGenerationResult:
        if vacancy is None:
            return ResumeGenerationResult(profile.markdown_content, self.name, {"required_terms": [], "matches": [], "gaps": []}, [])
        vacancy_text = " ".join(filter(None, [vacancy.role_title, vacancy.description])).casefold()
        profile_text = profile.markdown_content.casefold()
        fact_text = " ".join(f.fact for f in (facts or []) if f.confirmed).casefold()
        required = [term for term in self.supported_terms if term in vacancy_text]
        matches = [term for term in required if term in profile_text or term in fact_text]
        gaps = [term for term in required if term not in matches]
        gap_analysis = {
            "required_terms": required,
            "matches": matches,
            "gaps": gaps,
            "unsupported_claims_added": [],
        }
        content = f"<!-- Evidence-based adaptation for vacancy {vacancy.id}: {vacancy.role_title} -->\n\n{profile.markdown_content}"
        return ResumeGenerationResult(content, self.name, gap_analysis, [fact.id for fact in (facts or []) if fact.confirmed])
