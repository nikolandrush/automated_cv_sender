"""Read-only access to the versioned embedding benchmark report."""

import re
from pathlib import Path


REPORT_PATH = Path(__file__).resolve().parents[1] / "docs" / "embedding_benchmark_report.md"
MODEL_ROW = re.compile(r"^\| `([^`]+)` \| (\d+) \| ([0-9.]+) \| ([0-9.]+) \| ([0-9.]+) \| ([0-9.]+) \|$")


def load_embedding_benchmark() -> dict[str, object]:
    if not REPORT_PATH.exists():
        return {"status": "UNAVAILABLE", "reason": "Benchmark report has not been generated yet", "models": []}
    text = REPORT_PATH.read_text(encoding="utf-8")
    dataset_match = re.search(r"- Vacancies: (\d+).*\n- CVs: (\d+)", text)
    models = []
    for line in text.splitlines():
        match = MODEL_ROW.match(line.strip())
        if match:
            models.append({
                "name": match.group(1),
                "dimensions": int(match.group(2)),
                "batch_embedding_seconds": float(match.group(3)),
                "recall_at_1": float(match.group(4)),
                "recall_at_3": float(match.group(5)),
                "mrr": float(match.group(6)),
            })
    return {
        "status": "AVAILABLE" if models else "UNAVAILABLE",
        "current_model": "mxbai-embed-large",
        "current_model_version": "latest",
        "current_dimension": 1024,
        "evaluated_vacancies": int(dataset_match.group(1)) if dataset_match else None,
        "evaluated_cv_count": int(dataset_match.group(2)) if dataset_match else None,
        "gold_labels_status": "PROVISIONAL — human validation required",
        "models": models,
        "decision_rule": "Repeat the benchmark after accumulating more vacancies and manually confirmed matches.",
    }
