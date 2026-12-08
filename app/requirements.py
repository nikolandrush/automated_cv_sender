"""Shared technical-term and requirement extraction.

The pipeline needs two different notions:

* every technical term mentioned anywhere in a vacancy, and
* the subset that the vacancy actually treats as a hard requirement.

The original implementation marked *all* terms as mandatory as soon as the
description contained the word "requirements", which blocked suitable roles
because a single "preferred (Kubernetes)" clause made Kubernetes mandatory.
The scope-aware extraction below only collects terms from requirement-like
clauses and explicitly excludes "nice to have"/"preferred" clauses.
"""

from __future__ import annotations

import re

from app.normalization import normalize_text


TERM_RE = re.compile(
    r"\b(?:python|sql|postgresql|fastapi|docker|kubernetes|pytorch|tensorflow|"
    r"langchain|langgraph|llamaindex|rag|nlp|llm|openai|ollama|qdrant|pgvector|"
    r"aws|gcp|azure|kafka|airflow|pandas|numpy|scikit-learn|transformers|spacy|"
    r"spark|databricks|snowflake|graphql|mcp|a2a|embeddings?|retrieval|search|"
    r"agents?)\b",
    re.I,
)

# Terms that carry a strong stack signal. They are matched on the raw text so
# that names such as C#, .NET or ASP.NET survive normalization.
CRITICAL_RE = re.compile(
    r"(?i)(?<!\w)(c#|c\+\+|asp\.net|\.net|azure|gcp|google cloud|kubernetes|k8s|"
    r"kafka|golang|go|java|scala|kotlin|swift|ruby|php|rust|react|angular|vue|"
    r"terraform)(?!\w)"
)

REQUIRED_RE = re.compile(
    r"(?i)\b(?:required(?:\s+(?:qualifications?|skills?|experience))?|"
    r"requirements?|must[- ]have|must|mandatory|minimum qualifications?|"
    r"what we(?:'|’)re looking for|what you(?:'|’)ll need|"
    r"обов'язково|обов’язково|вимоги)\b"
)

OPTIONAL_RE = re.compile(
    r"(?i)\b(?:nice[- ]to[- ]have|preferred|will be a plus|would be a plus|"
    r"is a plus|considered a plus|a plus|bonus|advantage|optional|good to have|"
    r"плюсом|буде плюсом|бажано|перевага|необов'язково)\b"
)

OFFER_RE = re.compile(
    r"(?i)\b(?:company offers|what the company offers|we offer|benefits|"
    r"interview process|about (?:the )?(?:role|company)|your responsibilities|"
    r"key responsibilities|responsibilities|what you(?:'|’)ll do)\b"
)

# Split on sentence punctuation, headings and bullet markers. Colons are kept
# in the left-hand segment so a heading such as "Required skills:" starts the
# requirement scope for the following text.
_SEGMENT_RE = re.compile(r"(?<=[.;:!?])\s+|\n+|•|·")
_WHITESPACE_RE = re.compile(r"\s+")

# Terms that differ only by a plural suffix must compare as the same concept.
# Without this, a requirement for "agents" could not be satisfied by evidence
# containing "agent" (and vice versa), producing false hard-constraint blocks.
_TERM_CANONICAL = {
    "agents": "agent",
    "embeddings": "embedding",
    "transformers": "transformer",
}


def _canonical_term(term: str) -> str:
    return _TERM_CANONICAL.get(term, term)


def critical_terms(text: str) -> set[str]:
    """Return raw-text stack terms that normalization would otherwise damage."""
    return {_WHITESPACE_RE.sub(" ", match.group(0).casefold()).strip() for match in CRITICAL_RE.finditer(text or "")}


def extract_terms(text: str) -> set[str]:
    """All technical terms in ``text``, including critical raw-text terms."""
    normalized = {_canonical_term(normalize_text(match.group(0))) for match in TERM_RE.finditer(text or "")}
    return normalized | critical_terms(text)


def _segments(text: str) -> list[str]:
    return [segment.strip() for segment in _SEGMENT_RE.split(text or "") if segment and segment.strip()]


def _events(segment: str) -> list[tuple[int, str]]:
    events: list[tuple[int, str]] = []
    for match in OPTIONAL_RE.finditer(segment):
        events.append((match.start(), "optional"))
    for match in REQUIRED_RE.finditer(segment):
        events.append((match.start(), "required"))
    for match in OFFER_RE.finditer(segment):
        events.append((match.start(), "neutral"))
    events.sort(key=lambda item: item[0])
    return events


def extract_required_terms(text: str) -> set[str]:
    """Extract terms from hard-requirement scopes only.

    A requirement scope starts at a requirement marker (or a requirement
    heading) and ends at an offer/responsibility heading. An optional marker
    such as ``preferred`` or ``nice to have`` switches the scope to optional
    for the remainder of the clause. This keeps ``preferred (Kubernetes)`` from
    becoming a mandatory term while still treating a bulleted list under
    ``Requirements:`` as mandatory.
    """
    required: set[str] = set()
    mode = "neutral"
    for segment in _segments(text):
        events = _events(segment)
        cursor = 0
        for position, next_mode in events:
            chunk = segment[cursor:position]
            if mode == "required":
                required |= extract_terms(chunk)
            mode = next_mode
            cursor = position
        chunk = segment[cursor:]
        if mode == "required":
            required |= extract_terms(chunk)
    return required
