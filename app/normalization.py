import re
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = value.replace("&", " and ")
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()


def contains_term(text: str, term: str) -> bool:
    """Whole-word/phrase containment for normalized text.

    Naive substring checks made short keywords match inside unrelated words
    (``rag`` inside ``average`` and ``storage``), which produced false search
    profile matches. Normalized text is space separated, so a word-boundary
    pattern is sufficient.
    """
    if not text or not term:
        return False
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text) is not None


def role_similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, normalize_text(left), normalize_text(right)).ratio()


# Seniority, employment form and generic role nouns do not identify a role on
# their own. They are ignored when checking whether two similar-looking titles
# describe the same kind of work.
ROLE_NOISE_TERMS = {
    "senior",
    "junior",
    "middle",
    "mid",
    "lead",
    "principal",
    "staff",
    "head",
    "chief",
    "intern",
    "trainee",
    "engineer",
    "developer",
    "programmer",
    "manager",
    "specialist",
    "architect",
    "analyst",
    "officer",
    "director",
    "consultant",
    "designer",
    "administrator",
    "assistant",
    "and",
    "of",
    "the",
    "for",
    "in",
}


def role_terms(value: str | None) -> set[str]:
    """Return the meaningful words of a role title.

    Character-level similarity alone treats ``AI Engineer`` and ``QA Engineer``
    as a 0.91 match. Requiring at least one shared meaningful word prevents
    these false identity collisions.
    """
    return {
        token
        for token in normalize_text(value or "").split()
        if len(token) > 1 and token not in ROLE_NOISE_TERMS
    }


def roles_compatible(left: str | None, right: str | None) -> bool:
    left_terms = role_terms(left)
    right_terms = role_terms(right)
    return bool(left_terms and right_terms and left_terms & right_terms)


def normalize_posting_url(value: str | None) -> str | None:
    if not value:
        return None
    parts = urlsplit(value.strip())
    query = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True) if not key.casefold().startswith("utm_") and key.casefold() not in {"fbclid", "gclid"}]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), path, urlencode(query), ""))

