#!/usr/bin/env python3
"""Benchmark local Ollama embedding models against the project's live API data.

This is an evaluation utility only. It does not write to PostgreSQL, call the
matching engine, or alter API state.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import time
import urllib.request
from collections import defaultdict
from pathlib import Path


MODELS = [
    "qwen3-embedding:0.6b",
    "nomic-embed-text:latest",
    "mxbai-embed-large:latest",
]

PROFILE_ORDER = [
    "ai-engineer",
    "agentic-ai-engineer",
    "ml-engineer",
    "rag-ai-data-engineer",
    "ai-platform-inference",
]

KEYWORDS = {
    "ai-platform-inference": ["inference", "platform", "mlops", "model serving", "gpu", "kubernetes", "devops"],
    "agentic-ai-engineer": ["agent", "langgraph", "tool calling", "llm", "assistant", "mcp", "a2a"],
    "rag-ai-data-engineer": ["rag", "retrieval", "search", "embedding", "vector", "knowledge base", "elasticsearch"],
    "ml-engineer": ["machine learning", "computer vision", "pytorch", "tensorflow", "scikit", "forecast", "classification"],
    "ai-engineer": ["generative ai", "nlp", "llm", "recommendation", "python", "ai engineer"],
}

# Curated, title-reviewed benchmark set. The labels are deliberately explicit
# so generic words in a long vacancy description cannot create false gold data.
CURATED_GOLD = {
    117: "agentic-ai-engineer",
    39: "agentic-ai-engineer",
    83: "agentic-ai-engineer",
    81: "ai-platform-inference",
    51: "ai-platform-inference",
    50: "ai-platform-inference",
    54: "ml-engineer",
    92: "ml-engineer",
    23: "ml-engineer",
    13: "rag-ai-data-engineer",
    20: "rag-ai-data-engineer",
    64: "rag-ai-data-engineer",
    27: "ai-engineer",
    5: "ai-engineer",
    30: "ai-engineer",
}


def get_json(url: str) -> object:
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def post_json(url: str, payload: dict) -> object:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


def chunk_markdown(text: str, source: str) -> list[dict]:
    """Split markdown into typed, provenance-preserving contextual chunks."""
    chunks: list[dict] = []
    heading = "overview"
    buffer: list[str] = []
    for line in text.splitlines():
        match = re.match(r"^#{1,6}\s+(.+)$", line.strip())
        if match:
            if buffer:
                value = "\n".join(buffer).strip()
                if value:
                    chunks.append({"section_type": heading, "source": source, "text": value})
                buffer = []
            heading = match.group(1).strip().lower()
        elif line.strip():
            buffer.append(line.strip())
    if buffer:
        value = "\n".join(buffer).strip()
        if value:
            chunks.append({"section_type": heading, "source": source, "text": value})
    return chunks or [{"section_type": "overview", "source": source, "text": text.strip()}]


def vacancy_chunks(vacancy: dict) -> list[dict]:
    title = vacancy.get("role_title") or vacancy.get("title") or ""
    description = vacancy.get("description") or ""
    text = f"{title}\n{description}".strip()
    parts = [part.strip() for part in re.split(r"\n{2,}|(?<=[.!?])\s+(?=[A-Z][A-Za-z &/+-]{2,30}:)", text) if part.strip()]
    return [{"section_type": "title" if i == 0 else "description", "source": f"vacancy:{vacancy.get('id', 'unknown')}", "text": p} for i, p in enumerate(parts)]


def cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(a * a for a in left))
    norm_right = math.sqrt(sum(b * b for b in right))
    return dot / (norm_left * norm_right) if norm_left and norm_right else 0.0


def embed(model: str, texts: list[str], ollama_url: str) -> tuple[list[list[float]], float]:
    started = time.perf_counter()
    response = post_json(f"{ollama_url.rstrip('/')}/api/embed", {"model": model, "input": texts})
    elapsed = time.perf_counter() - started
    vectors = response.get("embeddings") if isinstance(response, dict) else None
    if not vectors:
        raise RuntimeError(f"{model}: Ollama returned no embeddings")
    return vectors, elapsed


def classify_gold(vacancy: dict) -> str:
    if vacancy.get("id") in CURATED_GOLD:
        return CURATED_GOLD[vacancy["id"]]
    text = f"{vacancy.get('role_title', '')} {vacancy.get('description', '')}".lower()
    scores = {profile: sum(text.count(keyword) for keyword in keywords) for profile, keywords in KEYWORDS.items()}
    return max(scores, key=scores.get)


def select_vacancies(vacancies: list[dict], per_profile: int) -> list[dict]:
    curated = [vacancy for vacancy in vacancies if vacancy.get("id") in CURATED_GOLD]
    if len(curated) == len(CURATED_GOLD):
        return sorted(curated, key=lambda vacancy: vacancy.get("id", 0), reverse=True)
    selected: list[dict] = []
    used: set[int] = set()
    for profile in PROFILE_ORDER:
        candidates = []
        for vacancy in vacancies:
            vacancy_id = vacancy.get("id")
            if vacancy_id in used:
                continue
            text = f"{vacancy.get('role_title', '')} {vacancy.get('description', '')}".lower()
            score = sum(text.count(keyword) for keyword in KEYWORDS[profile])
            if score:
                candidates.append((score, vacancy))
        for _, vacancy in sorted(candidates, key=lambda item: (item[0], item[1].get("id", 0)), reverse=True)[:per_profile]:
            used.add(vacancy.get("id"))
            selected.append(vacancy)
    return selected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://localhost:8000/api")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434")
    parser.add_argument("--per-profile", type=int, default=3)
    parser.add_argument("--output", default="docs/embedding_benchmark_report.md")
    args = parser.parse_args()

    vacancies = get_json(f"{args.api.rstrip('/')}/vacancies")
    resumes = get_json(f"{args.api.rstrip('/')}/resume-profiles")
    vacancies = select_vacancies(vacancies, args.per_profile)
    resumes_by_slug = {resume["slug"]: resume for resume in resumes}
    resumes = [resumes_by_slug[slug] for slug in PROFILE_ORDER if slug in resumes_by_slug]
    if len(resumes) != 5:
        raise RuntimeError(f"Expected five CVs, found {len(resumes)}")
    if len(vacancies) < 5:
        raise RuntimeError("Not enough representative vacancies selected")

    v_chunks = {vacancy["id"]: vacancy_chunks(vacancy) for vacancy in vacancies}
    r_chunks = {resume["slug"]: chunk_markdown(resume.get("markdown_content") or "", f"resume:{resume['id']}") for resume in resumes}
    all_chunks = []
    for chunks in v_chunks.values():
        all_chunks.extend(chunks)
    for chunks in r_chunks.values():
        all_chunks.extend(chunks)
    dedupe: dict[str, dict] = {}
    for chunk in all_chunks:
        dedupe.setdefault(hashlib.sha256(chunk["text"].encode()).hexdigest(), chunk)
    all_chunks = list(dedupe.values())

    report = ["# Local Embedding Benchmark", "", "This report is generated from live Djinni vacancy data and the five active CV profiles. It is an evaluation artifact only; no database or API state is modified.", "", f"- Vacancies: {len(vacancies)} ({args.per_profile} per provisional profile bucket)", f"- CVs: {len(resumes)}", "- Aggregation: for each vacancy chunk, maximum cosine similarity over CV chunks; final score is the mean of those maxima.", "- Gold labels: provisional semantic buckets generated from vacancy text keyword evidence and must be human-validated before using the result as a release gate.", ""]
    report.append("## Evaluation set")
    report.append("")
    report.append("| Vacancy | Provisional gold profile |")
    report.append("|---|---|")
    for vacancy in vacancies:
        report.append(f"| #{vacancy.get('id')} — {vacancy.get('role_title', '').replace('|', '/')[:100]} | `{classify_gold(vacancy)}` |")

    model_results = []
    for model in MODELS:
        started = time.perf_counter()
        vectors, embed_seconds = embed(model, [chunk["text"] for chunk in all_chunks], args.ollama)
        vector_by_hash = {hashlib.sha256(chunk["text"].encode()).hexdigest(): vector for chunk, vector in zip(all_chunks, vectors)}
        dimensions = len(vectors[0])
        rankings = {}
        for vacancy in vacancies:
            vacancy_vectors = [vector_by_hash[hashlib.sha256(chunk["text"].encode()).hexdigest()] for chunk in v_chunks[vacancy["id"]]]
            scores = {}
            for resume in resumes:
                resume_vectors = [vector_by_hash[hashlib.sha256(chunk["text"].encode()).hexdigest()] for chunk in r_chunks[resume["slug"]]]
                per_chunk = [max(cosine(v, r) for r in resume_vectors) for v in vacancy_vectors]
                scores[resume["slug"]] = sum(per_chunk) / len(per_chunk)
            rankings[vacancy["id"]] = sorted(scores, key=scores.get, reverse=True)

        reciprocal_rank = 0.0
        recall_at_1 = 0
        recall_at_3 = 0
        for vacancy in vacancies:
            ranking = rankings[vacancy["id"]]
            gold = classify_gold(vacancy)
            rank = ranking.index(gold) + 1 if gold in ranking else len(ranking) + 1
            reciprocal_rank += 1 / rank
            recall_at_1 += rank <= 1
            recall_at_3 += rank <= 3
        count = len(vacancies)
        model_results.append((model, dimensions, embed_seconds, recall_at_1 / count, recall_at_3 / count, reciprocal_rank / count, rankings))

    report.extend(["", "## Model comparison", "", "| Model | Dimensions | Batch embedding seconds | Recall@1 | Recall@3 | MRR |", "|---|---:|---:|---:|---:|---:|"])
    for model, dimensions, seconds, r1, r3, mrr, _ in model_results:
        report.append(f"| `{model}` | {dimensions} | {seconds:.2f} | {r1:.3f} | {r3:.3f} | {mrr:.3f} |")
    report.extend(["", "## Rankings by model", ""])
    for model, _, _, _, _, _, rankings in model_results:
        report.append(f"### `{model}`")
        report.append("")
        for vacancy in vacancies:
            labels = " > ".join(rankings[vacancy["id"]])
            report.append(f"- #{vacancy.get('id')} {vacancy.get('role_title', '')[:90]}: {labels}")
        report.append("")
    report.extend(["## Decision rule", "", "Do not select a production model from this provisional run alone. First validate the gold labels with a human reviewer, then prefer the model with the best MRR and Recall@3 subject to acceptable latency and memory. Re-run the benchmark after label validation and before implementing the Matching Engine.", ""])
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(report), encoding="utf-8")
    print(json.dumps({"output": str(output), "vacancies": len(vacancies), "models": [result[0] for result in model_results]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
