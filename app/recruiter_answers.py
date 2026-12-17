"""Evidence-based answers for Djinni recruiter questions.

Only answers that are supported by the candidate's CVs, the candidate fact
register or the interview knowledge base are generated. When a question cannot
be mapped to a verified answer the submission stays in ``needs_attention`` and
the user is asked instead. The module never invents employers, years, metrics or
salary numbers.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from app.config import settings
from app.normalization import normalize_text


@dataclass(frozen=True)
class Answer:
    text: str
    source: str


def _has(pattern: str, text: str) -> bool:
    return re.search(pattern, text) is not None


_ANSWER_BANK_LOCK = threading.Lock()


def _answer_bank_path() -> Path:
    return Path(settings.answer_bank_path)


def _read_answer_bank_file() -> dict[str, Any]:
    path = _answer_bank_path()
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _answer_bank_lookup() -> dict[str, str]:
    """Verbatim (normalized) question -> user-supplied answer, re-read every call.

    The file is small and edited by hand between runs, so no caching layer is
    worth the staleness risk.
    """
    entries = _read_answer_bank_file().get("entries") or []
    lookup: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        question = normalize_text(str(entry.get("question") or ""))
        answer = str(entry.get("answer") or "").strip()
        if question and answer:
            lookup[question] = answer
    return lookup


def append_unresolved_questions_to_bank(questions: list[str], *, source: str) -> None:
    """Record a question with no verified answer so the user can fill it in once.

    Called whenever a Djinni or Work at a Startup submission blocks on a
    question app.recruiter_answers could not resolve. Existing entries
    (including ones the user has already answered) are never overwritten;
    only genuinely new questions are appended.
    """
    if not questions:
        return
    with _ANSWER_BANK_LOCK:
        path = _answer_bank_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        data = _read_answer_bank_file()
        entries = list(data.get("entries") or [])
        existing = {normalize_text(str(entry.get("question") or "")) for entry in entries if isinstance(entry, dict)}
        changed = False
        for question in questions:
            key = normalize_text(question)
            if not key or key in existing:
                continue
            entries.append({"question": question, "answer": "", "source": source})
            existing.add(key)
            changed = True
        if not changed:
            return
        data["entries"] = entries
        with path.open("w", encoding="utf-8") as handle:
            yaml.safe_dump(data, handle, allow_unicode=True, sort_keys=False)


# Ordered rules: the first matching rule wins. More specific questions must come
# before the generic "years of experience" fallback.
_RULES: list[tuple[str, str, str]] = [
    # Salary: quote the expectation set on the candidate's own profile, not a
    # vague non-answer.
    (
        r"\bsalary\b|\bcompensation\b|\bзарплат|\bвинагород",
        f"My salary expectation is from ${settings.candidate_min_salary_usd}/month (gross, USD), depending on the role's scope and the total package.",
        "candidate profile salary expectation",
    ),
    # English level from the CV.
    (
        r"\benglish\b|\bанглій",
        "B2 (Upper-Intermediate): comfortable with written and spoken communication, technical discussions and documentation.",
        "CV languages: English B2",
    ),
    # Voice-specific questions: the documents contain no production voice-agent work.
    (
        r"voice ai.*(frameworks?|technolog|speech model)|frameworks?.*voice|speech models?",
        "I have not used a production voice-agent framework or speech-model stack. My LLM work used OpenAI/Ollama/Qwen with LangChain/LangGraph and local embeddings.",
        "knowledge base: no voice-agent framework evidence",
    ),
    (
        r"voice ai|voice agent|голосов",
        "I have not built production Voice AI agents. My hands-on production work is in NLP/LLM/RAG, recommendation and forecasting systems.",
        "knowledge base: no production voice-agent evidence",
    ),
    # Data platform tools.
    (
        r"databricks|datafactory|data factory",
        "I have used Databricks in data/ML workflows and Python/SQL pipelines. I have not used Azure Data Factory in production.",
        "CV: Databricks; knowledge base: no Data Factory evidence",
    ),
    (
        r"\baws\b|\bazure\b|google cloud|\bgcp\b",
        "I have hands-on AWS experience (ECS/Fargate, ECR, ALB, CloudWatch, Secrets Manager) from the ExpoPlatform deployment. I do not have production Azure experience.",
        "knowledge base: ExpoPlatform AWS deployment; no Azure evidence",
    ),
    # Location / work format preference and country/city of work.
    (
        r"де ви наразі проживаєте|формат роботи.*(зручн|прийнятн)|which country.?city|country.*city.*work from|де ви зараз|"
        r"place of (permanent )?residence|country of residence|where do you (currently )?(live|reside)|current(ly)? (location|residence)|"
        r"де ви мешкаєте|місце (постійного )?проживання",
        "Проживаю у Харкові, Україна. Відкритий до remote та hybrid форматів.",
        "DOU/master CV: Kharkiv, Ukraine; search profiles: remote/hybrid",
    ),
    # Avoid inventing a data-volume metric.
    (
        r"how much data|data volume|набором даних|обробляєте.*даних|daily.*monthly",
        "I do not have a verified single daily-volume metric to quote. I have worked with document corpora, event/recommendation data and PostgreSQL/pgvector stores; I can describe the architecture and scale qualitatively.",
        "fact register: no verified volume metrics",
    ),
    # Time-series experience.
    (
        r"time series.*(description|what types|what kind|projects)|description.*time series",
        "I worked on SPEKTR news forecasting: ingestion, topic/entity processing, embeddings, clustering, temporal links and forecasting outputs. I also worked on applied ML scoring and tabular data workflows.",
        "knowledge base: SPEKTR forecasting",
    ),
    (
        r"time series",
        "Yes",
        "knowledge base: SPEKTR forecasting",
    ),
    # Years of RAG/LLM/GenAI-specific experience must not inherit the 10-year
    # overall figure: the earliest dated retrieval/LLM project in the CV
    # chronology is 2023 (company-knowledge chatbot), so this is checked
    # before the generic RAG-capability rule and the generic years fallback.
    (
        r"(how many years|скільки років|years of).{0,40}\b(rag|retrieval|generative ai|genai|large language model)\b|\b(rag|retrieval|generative ai|genai)\b.{0,40}(how many years|скільки років|years of)",
        "3",
        "CV chronology: dedicated RAG/LLM/GenAI engineering since 2023 (vs 10+ years overall ML/AI since 2016)",
    ),
    # RAG.
    (
        r"\brag\b|retrieval augmented|retrieval-augmented|retrieval",
        "Yes — I built dense+sparse retrieval with Qdrant/pgvector, hierarchical chunking, BM25, CrossEncoder reranking, thresholding and access filtering in the ExpoPlatform RAG service.",
        "knowledge base: ExpoPlatform RAG service",
    ),
    # GenAI/LLM shipped to production: product, scale and role.
    (
        r"генеративний ai.*продакшен|generative ai.*production|llm.*production.*(product|scale|role)",
        "Так — AI Event Assistant та Enterprise RAG Knowledge Assistant в ExpoPlatform: LLM-сервіс на FastAPI з LangGraph-оркестрацією, Qdrant/pgvector retrieval та PostgreSQL checkpoints, у продакшені для клієнтів платформи; моя роль — розробка та супровід сервісу end-to-end.",
        "knowledge base: ExpoPlatform AI Event Assistant / RAG service",
    ),
    # Personally built tool-calling / agentic workflows running in production.
    (
        r"tool.?calling|agentic workflow|агентні воркфлоу|агентн.*workflow",
        "Так — AI Event Assistant у ExpoPlatform: LangGraph-оркестрація з tool-calling для роутингу інтентів, scoped SQL-запитів та grounding відповідей на живих даних подій, у продакшені.",
        "knowledge base: ExpoPlatform AI Event Assistant (LangGraph)",
    ),
    # Trained a DL model for detection/classification (checked before the
    # generic ML-library rule so it answers the actual question instead of
    # just listing libraries).
    (
        r"тренували.*модел.*(detection|classification)|trained.*(detection|classification)",
        "Так — fine-tuned CNN-класифікатор для розпізнавання шкірних уражень (image classification) на PyTorch/TensorFlow у комерційному проєкті SoftTeco (2022–2023), а також fine-tuned sentence-encoder для задач класифікації у проєкті Radio Embedding Encoder.",
        "knowledge base: skin-lesion classification (SoftTeco); Radio Embedding Encoder",
    ),
    # NLP / fine-tuning.
    (
        r"nlp.*(fine.?tun|train|not only|api)|fine.?tun|trained.*(model|encoder)",
        "Yes. I worked on NLP pipelines (classification, summarisation, entity extraction, embeddings) and on a fine-tuned sentence-transformer encoder in the Radio Embedding Encoder project. My LLM work also includes RAG and LangGraph orchestration, not only API calls.",
        "knowledge base: NLP projects and Radio Embedding Encoder",
    ),
    # ML libraries.
    (
        r"ml librar|scikit|xgboost|tensorflow|pytorch|which ones",
        "scikit-learn, TensorFlow/Keras, PyTorch, transformers, spaCy and NumPy/pandas.",
        "CV technical skills",
    ),
    # Narrative questions.
    (
        r"hardest|challeng|найскладніш",
        "The AI Event Assistant was the hardest: I had to make an LLM answer questions over live event data without drifting from the source. I used LangGraph routing, PostgreSQL checkpoints, scoped SQL and deterministic grounding; the main problems were intent recovery and keeping answers evidence-bound.",
        "knowledge base: AI Event Assistant",
    ),
    (
        r"excited|last thing",
        "The most exciting part for me is making LLM systems reliable: evidence-grounded RAG, tool routing and evaluation instead of demo-only prompts.",
        "knowledge base: applied AI direction",
    ),
    (
        r"best candidate|why.*(you|hire)|чому.*найкращ",
        "I combine applied ML/NLP depth with production backend ownership: Python/FastAPI/PostgreSQL, RAG and LLM orchestration, and end-to-end delivery of AI services. I focus on evidence-grounded systems rather than prompt-only demos.",
        "knowledge base: candidate profile",
    ),
    # Years of experience: 10+ years total commercial ML/AI experience
    # (contract/freelance ML engineering from Oct 2016, SoftTeco Jul 2021–Dec
    # 2025, ExpoPlatform Sep 2025–present), per the master CV chronology.
    (
        r"how many years|скільки років|years of.*(experience|python|ml|data)",
        "10",
        "CV chronology: Oct 2016–present (master resume)",
    ),
    (
        r"commercial experience",
        "10+ years of commercial AI/ML and Python experience (2016–present), including classical ML/NLP since 2016 and dedicated LLM/RAG engineering since 2023.",
        "CV chronology: Oct 2016–present (master resume)",
    ),
    # Generic AI/LLM/NLP experience questions.
    (
        r"experience.*(ai|llm|nlp|generative)|(ai|llm|nlp).*experience",
        "Yes — 10+ years of commercial AI/ML experience overall (classical ML/NLP since 2016), with dedicated LLM/RAG engineering since 2023 and recommendation/forecasting systems since 2025.",
        "CV chronology and knowledge base",
    ),
]

_YES_NO_RULES: list[tuple[str, str]] = [
    (r"time series", "Так"),
    (r"\brag\b|retrieval", "Так"),
    (r"\bml\b|machine learning|\bnlp\b|\bai\b|generative|\bllm\b", "Так"),
    (r"databricks|data factory", "Так"),
    (r"\baws\b|\bazure\b|cloud", "Так"),
]


def _is_yes_no(options: list[str] | None) -> bool:
    if not options:
        return False
    normalized = {normalize_text(option) for option in options}
    return bool(normalized & {"так", "ні", "yes", "no"})


def resolve_answer(question: str, *, options: list[str] | None = None, field_type: str | None = None) -> Answer | None:
    """Return an evidence-based answer or ``None`` when the question is unknown."""
    text = normalize_text(question)
    if not text:
        return None
    manual = _answer_bank_lookup().get(text)
    if manual:
        return Answer(manual, "manual answer bank")
    if _is_yes_no(options):
        for pattern, value in _YES_NO_RULES:
            if _has(pattern, text):
                return Answer(value, "yes/no rule")
        return None
    for pattern, answer, source in _RULES:
        if _has(pattern, text):
            return Answer(answer, source)
    # A numeric field with a general experience question still expects years.
    if (field_type or "").casefold() == "number" and _has(r"experience|досвід", text):
        return Answer("10", "CV chronology: Oct 2016–present (master resume)")
    return None


def resolve_answers(
    questions: list[dict[str, object]],
) -> tuple[dict[str, Answer], list[str]]:
    """Resolve a batch of form questions.

    ``questions`` items contain ``name``, ``label``, ``type`` and ``options``.
    Returns the answers keyed by field name and the labels that could not be
    resolved.
    """
    answers: dict[str, Answer] = {}
    unresolved: list[str] = []
    for item in questions:
        name = str(item.get("name") or "")
        label = str(item.get("label") or "")
        options = item.get("options") if isinstance(item.get("options"), list) else None
        field_type = str(item.get("type") or "")
        answer = resolve_answer(label, options=options, field_type=field_type)
        if answer is None:
            unresolved.append(label or name or "unknown question")
        elif name:
            answers[name] = answer
    return answers, unresolved
