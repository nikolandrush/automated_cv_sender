"""Semantic vacancy-to-CV matching with local Ollama embeddings.

The module deliberately keeps vector storage behind VectorStore and performs
cosine similarity in Python. It is deterministic apart from the embedding
provider and never selects a default/first CV when confidence is insufficient.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass
from typing import Protocol

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import CandidateFact, EmbeddingCache, ResumeProfile, RoleProfile, SemanticMatch, Vacancy
from app.normalization import contains_term, normalize_text
from app.requirements import extract_required_terms, extract_terms


SECTION_RE = re.compile(r"^(?:#{1,6}\s+|(?:key responsibilities|responsibilities|requirements|required qualifications|must have|nice to have|skills|technical skills)\s*:?$)", re.I)


@dataclass(frozen=True)
class ContextChunk:
    chunk_type: str
    source: str
    entity_id: str | None
    text: str


@dataclass(frozen=True)
class EmbeddingMetadata:
    model_name: str
    model_version: str
    dimension: int


class EmbeddingProvider(Protocol):
    metadata: EmbeddingMetadata

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class OllamaEmbeddingProvider:
    def __init__(self, base_url: str | None = None, model: str | None = None, version: str | None = None, dimension: int | None = None) -> None:
        self.base_url = _validate_loopback(base_url or settings.local_llm_base_url)
        self.metadata = EmbeddingMetadata(model or settings.embedding_model, version or settings.embedding_model_version, dimension or settings.embedding_dimension)
        self.timeout = settings.embedding_timeout_seconds

    def embed(self, texts: list[str]) -> list[list[float]]:
        response = httpx.post(f"{self.base_url}/api/embed", json={"model": self.metadata.model_name, "input": texts}, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        vectors = payload.get("embeddings")
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise RuntimeError("Ollama returned an invalid embedding batch")
        actual_dimension = len(vectors[0]) if vectors else 0
        if actual_dimension != self.metadata.dimension:
            raise RuntimeError(f"Embedding dimension mismatch: configured {self.metadata.dimension}, received {actual_dimension}")
        return vectors


class VectorStore(Protocol):
    def get_or_create(self, chunk: ContextChunk, provider: EmbeddingProvider) -> list[float]: ...

    def invalidate(self, *, source: str | None = None, entity_id: str | None = None, model_name: str | None = None, model_version: str | None = None) -> int: ...


class PostgresVectorStore:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_or_create(self, chunk: ContextChunk, provider: EmbeddingProvider) -> list[float]:
        metadata = provider.metadata
        text_hash = hashlib.sha256(chunk.text.encode("utf-8")).hexdigest()
        cached = self.db.scalar(select(EmbeddingCache).where(
            EmbeddingCache.chunk_type == chunk.chunk_type,
            EmbeddingCache.source == chunk.source,
            EmbeddingCache.entity_id == chunk.entity_id,
            EmbeddingCache.text_hash == text_hash,
            EmbeddingCache.model_name == metadata.model_name,
            EmbeddingCache.model_version == metadata.model_version,
        ))
        if cached is not None:
            if cached.dimension != metadata.dimension:
                raise RuntimeError("Cached embedding dimension does not match configured model")
            return list(cached.embedding)
        vector = provider.embed([chunk.text])[0]
        self.db.add(EmbeddingCache(chunk_type=chunk.chunk_type, source=chunk.source, entity_id=chunk.entity_id, text_hash=text_hash, model_name=metadata.model_name, model_version=metadata.model_version, dimension=metadata.dimension, embedding=vector))
        self.db.flush()
        return vector

    def invalidate(self, *, source: str | None = None, entity_id: str | None = None, model_name: str | None = None, model_version: str | None = None) -> int:
        query = select(EmbeddingCache)
        if source is not None:
            query = query.where(EmbeddingCache.source == source)
        if entity_id is not None:
            query = query.where(EmbeddingCache.entity_id == entity_id)
        if model_name is not None:
            query = query.where(EmbeddingCache.model_name == model_name)
        if model_version is not None:
            query = query.where(EmbeddingCache.model_version == model_version)
        rows = list(self.db.scalars(query))
        for row in rows:
            self.db.delete(row)
        self.db.flush()
        return len(rows)


def _validate_loopback(url: str) -> str:
    from app.local_model import validate_local_endpoint

    return validate_local_endpoint(url, allow_private=settings.local_llm_allow_private_network)


def _terms(text: str) -> set[str]:
    return extract_terms(text)


def candidate_evidence_terms(profiles: list[ResumeProfile], facts: list[CandidateFact]) -> set[str]:
    """Technical terms evidenced anywhere in the candidate's five CVs/facts.

    Hard-constraint eligibility must use the candidate's full evidence base,
    not only the CV currently being ranked. A skill may appear in one tailored
    CV and not another; treating that as a candidate-level gap caused suitable
    roles to be blocked or pushed into an unnecessary semantic review.
    """
    text = " ".join([profile.markdown_content for profile in profiles] + [fact.fact for fact in facts if fact.confirmed])
    return _terms(text)


def _split_sections(text: str, default: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current = default
    buffer: list[str] = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if SECTION_RE.match(line):
            if buffer:
                sections.append((current, "\n".join(buffer).strip()))
                buffer = []
            current = re.sub(r"^#+\s*", "", line).rstrip(":").casefold().replace(" ", "_")
        else:
            buffer.append(line)
    if buffer:
        sections.append((current, "\n".join(buffer).strip()))
    return sections


def vacancy_chunks(vacancy: Vacancy) -> list[ContextChunk]:
    chunks = [ContextChunk("title", f"vacancy:{vacancy.id}", str(vacancy.id), vacancy.role_title)]
    for section, text in _split_sections(vacancy.description or "", "description"):
        for index, paragraph in enumerate(re.split(r"\n{2,}", text)):
            paragraph = paragraph.strip()
            if paragraph:
                chunk_type = "requirements" if "require" in section or "must" in section else "responsibilities" if "respons" in section else section
                chunks.append(ContextChunk(chunk_type, f"vacancy:{vacancy.id}:{section}", f"{vacancy.id}:{index}", paragraph))
    return chunks


def resume_chunks(profile: ResumeProfile) -> list[ContextChunk]:
    chunks = []
    for section, text in _split_sections(profile.markdown_content, "summary"):
        chunks.append(ContextChunk("technology" if "skill" in section or "stack" in section else "experience" if "experience" in section or "work" in section else "summary" if "profile" in section or section == "summary" else "project", f"resume:{profile.id}:{section}", str(profile.id), text))
    return chunks


def fact_chunks(facts: list[CandidateFact]) -> list[ContextChunk]:
    return [ContextChunk("candidate_fact", f"candidate_fact:{fact.id}:{fact.source_document}", str(fact.id), fact.fact) for fact in facts if fact.confirmed]


def extract_requirements(vacancy: Vacancy) -> dict[str, object]:
    description = vacancy.description or ""
    required_terms = extract_required_terms(description)
    return {
        "required_terms": sorted(required_terms),
        "all_terms": sorted(extract_terms(f"{vacancy.role_title} {description}")),
        "location": getattr(vacancy, "location", None),
        "work_format": getattr(vacancy, "work_format", None),
        "hard_constraints": [item for item in (getattr(vacancy, "location", None), getattr(vacancy, "work_format", None)) if item],
    }


def cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0


def _role_score(vacancy: Vacancy, profile: ResumeProfile, roles: list[RoleProfile]) -> tuple[float, list[str]]:
    title = normalize_text(vacancy.role_title)
    generic = {"senior", "lead", "engineer", "developer", "technical", "ai", "systems", "specialist"}
    compatible = []
    explicit = False
    for role in roles:
        names = [role.canonical_title, *(role.aliases or [])]
        role_tokens = set(normalize_text(role.canonical_title).split()) - generic
        direct = any(contains_term(title, normalize_text(name)) or (len(title.split()) >= 2 and contains_term(normalize_text(name), title)) for name in names)
        contextual = bool(role_tokens) and len(role_tokens & set(title.split())) >= 1
        if direct or contextual:
            compatible.append(role.canonical_title)
            # Explicit association only counts for a direct title match. A
            # single shared token such as "data" must not make an unrelated CV
            # the explicit primary match for a Data Analyst vacancy.
            if direct and role.associated_resume_profile_id == profile.id:
                explicit = True
    if explicit:
        return 1.0, compatible
    if compatible:
        return 0.75, compatible
    if any(normalize_text(item) in title for item in (profile.target_titles or [])):
        return 0.65, []
    return 0.0, []


def _persist_match(db: Session, vacancy: Vacancy, profile: ResumeProfile, metadata: EmbeddingMetadata, item: dict[str, object]) -> None:
    existing = db.scalar(select(SemanticMatch).where(SemanticMatch.vacancy_id == vacancy.id, SemanticMatch.resume_profile_id == profile.id, SemanticMatch.model_name == metadata.model_name, SemanticMatch.model_version == metadata.model_version))
    if existing is None:
        existing = SemanticMatch(vacancy_id=vacancy.id, resume_profile_id=profile.id, model_name=metadata.model_name, model_version=metadata.model_version, dimension=metadata.dimension, status=str(item["status"]), score=float(item["score"]), components=item["components"], explanation=item["explanation"])
        db.add(existing)
    else:
        existing.dimension = metadata.dimension
        existing.status = str(item["status"])
        existing.score = float(item["score"])
        existing.components = item["components"]
        existing.explanation = item["explanation"]


def match_vacancy(db: Session, vacancy: Vacancy, provider: EmbeddingProvider | None = None) -> dict[str, object]:
    provider = provider or OllamaEmbeddingProvider()
    profiles = list(db.scalars(select(ResumeProfile).where(ResumeProfile.status != "archived").order_by(ResumeProfile.id)))
    roles = list(db.scalars(select(RoleProfile).where(RoleProfile.enabled.is_(True))))
    facts = list(db.scalars(select(CandidateFact).where(CandidateFact.confirmed.is_(True))))
    if len(profiles) != 5:
        return {"status": "NEEDS_USER_INPUT", "reason": f"Expected five active CVs, found {len(profiles)}", "ranking": [], "model": provider.metadata.__dict__}
    try:
        store = PostgresVectorStore(db)
        v_chunks = vacancy_chunks(vacancy)
        v_vectors = [store.get_or_create(chunk, provider) for chunk in v_chunks]
        results = []
        requirements = extract_requirements(vacancy)
        required_terms = set(requirements["required_terms"])
        evidence_terms = candidate_evidence_terms(profiles, facts)
        all_terms = set(requirements["all_terms"])
        candidate_technical = len(all_terms & evidence_terms) / max(1, len(all_terms))
        for profile in profiles:
            chunks = resume_chunks(profile)
            vectors = [store.get_or_create(chunk, provider) for chunk in chunks]
            evidence_chunks = fact_chunks(facts)
            score_pairs = []
            for v_chunk, v_vector in zip(v_chunks, v_vectors):
                best = max((cosine_similarity(v_vector, r_vector), chunk) for r_vector, chunk in zip(vectors, chunks))
                score_pairs.append((best[0], v_chunk, best[1]))
            semantic = sum(pair[0] for pair in score_pairs) / max(1, len(score_pairs))
            profile_terms = _terms(profile.markdown_content)
            matched_terms = sorted(all_terms & profile_terms)
            technical = len(matched_terms) / max(1, len(all_terms))
            matched_required = sorted(required_terms & evidence_terms)
            missing_required = sorted(required_terms - evidence_terms)
            evidence = len(matched_required) / max(1, len(required_terms)) if required_terms else min(1.0, len(evidence_chunks) / 3)
            role_score, compatible_roles = _role_score(vacancy, profile, roles)
            hard_pass = not missing_required
            total = 0.5 * semantic + 0.2 * technical + 0.15 * evidence + 0.15 * role_score
            status = "ELIGIBLE" if hard_pass else "BLOCKED_HARD_CONSTRAINT"
            explanation = {
                "matched_terms": matched_terms,
                "required_terms_met": matched_required,
                "missing_required_terms": missing_required,
                "compatible_role_profiles": compatible_roles,
                "evidence_fact_ids": [fact.id for fact in facts if _terms(fact.fact) & set(matched_terms)],
                "supporting_chunks": [{"vacancy_source": pair[1].source, "cv_source": pair[2].source, "similarity": round(pair[0], 6)} for pair in sorted(score_pairs, key=lambda pair: pair[0], reverse=True)[:5]],
                "reason": "hard constraints satisfied" if hard_pass else "mandatory requirements are not evidenced by this CV or confirmed facts",
            }
            item = {"resume_profile_id": profile.id, "resume_profile_name": profile.name, "status": status, "score": round(total, 6), "components": {"semantic_similarity": round(semantic, 6), "technical_matching": round(technical, 6), "candidate_technical_matching": round(candidate_technical, 6), "candidate_facts_evidence": round(evidence, 6), "role_profile_compatibility": round(role_score, 6)}, "explanation": explanation}
            results.append(item)
            _persist_match(db, vacancy, profile, provider.metadata, item)
        results.sort(key=lambda item: (item["status"] == "ELIGIBLE", item["score"]), reverse=True)
        top_eligible = [item for item in results if item["status"] == "ELIGIBLE"]
        # When the vacancy title directly names a configured role, the CV that
        # is explicitly associated with that role is the intended one. This
        # removes the need for a wide score margin between five CVs that all
        # belong to the same candidate.
        title = normalize_text(vacancy.role_title)
        direct_profile_ids: set[int] = set()
        for role in roles:
            names = [role.canonical_title, *(role.aliases or [])]
            direct = any(
                contains_term(title, normalize_text(name))
                or (len(title.split()) >= 2 and contains_term(normalize_text(name), title))
                for name in names
            )
            if direct and role.associated_resume_profile_id is not None:
                direct_profile_ids.add(role.associated_resume_profile_id)
        preferred = [item for item in top_eligible if item["resume_profile_id"] in direct_profile_ids]
        pool = preferred or top_eligible
        pool.sort(key=lambda item: item["score"], reverse=True)
        best = pool[0] if pool else None
        margin = float(pool[0]["score"]) - float(pool[1]["score"]) if len(pool) > 1 else 1.0
        # A role-associated CV is tailored to the vacancy direction. Its own
        # technical section may omit a tool that is documented in another CV,
        # so the candidate-wide technical coverage is enough for that CV. The
        # per-CV score still ranks the five CVs against each other.
        profile_technical = float(best["components"]["technical_matching"]) if best else 0.0
        candidate_technical = float(best["components"]["candidate_technical_matching"]) if best else 0.0
        technical_ok = bool(best) and (profile_technical >= settings.semantic_match_min_technical or (bool(preferred) and candidate_technical >= settings.semantic_match_min_technical))
        confidence = bool(best) and float(best["score"]) >= settings.semantic_match_min_score and technical_ok and (bool(preferred) or len(pool) == 1 or margin >= settings.semantic_match_min_margin)
        status = "MATCHED" if confidence else "NEEDS_USER_INPUT"
        reason = None if confidence else "No sufficiently confident eligible CV; user selection or review is required"
        db.commit()
        return {"status": status, "reason": reason, "selected_resume_profile_id": best["resume_profile_id"] if confidence else None, "model": provider.metadata.__dict__, "requirements": requirements, "ranking": results}
    except Exception as exc:
        db.rollback()
        return {"status": "NEEDS_USER_INPUT", "reason": f"Embedding component unavailable or failed: {exc}", "ranking": [], "model": provider.metadata.__dict__}
