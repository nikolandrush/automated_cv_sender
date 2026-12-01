"""Load the five reviewed Markdown CV drafts into ResumeProfile records.

Run from the repository root with DATABASE_URL pointing at PostgreSQL:
    .venv/bin/python scripts/seed_resume_profiles.py
"""
from pathlib import Path

from sqlalchemy import select

from app.db import SessionLocal
from app.models import ResumeProfile


ROOT = Path(__file__).resolve().parents[1]
RESUMES = ROOT / "docs" / "resumes"

PROFILES = [
    ("ai-engineer", "AI Engineer", ["Applied AI Engineer", "Generative AI Engineer"], "CV_AI_Engineer.md"),
    ("agentic-ai-engineer", "Agentic AI Engineer", ["Agentic AI Engineer", "LLM Engineer", "AI Integration Engineer"], "CV_Agentic_AI_Engineer.md"),
    ("ml-engineer", "Machine Learning Engineer", ["Machine Learning Engineer", "Applied ML Engineer", "AI/ML Engineer"], "CV_ML_Engineer.md"),
    ("rag-ai-data-engineer", "RAG / AI Data Engineer", ["RAG Engineer", "AI Search Engineer", "AI Data Engineer"], "CV_RAG_AI_Data_Engineer.md"),
    ("ai-platform-inference", "AI Platform / Inference Engineer", ["AI Platform Engineer", "AI Inference Engineer", "LLM Infrastructure Engineer"], "CV_AI_Platform_Inference.md"),
]


def main() -> None:
    with SessionLocal.begin() as db:
        for slug, name, titles, filename in PROFILES:
            content = (RESUMES / filename).read_text(encoding="utf-8")
            profile = db.scalar(select(ResumeProfile).where(ResumeProfile.slug == slug))
            if profile is None:
                profile = ResumeProfile(slug=slug, name=name, target_titles=titles, markdown_content=content, status="draft")
                db.add(profile)
            else:
                profile.name = name
                profile.target_titles = titles
                profile.markdown_content = content
                profile.status = "draft"
    print(f"Loaded {len(PROFILES)} resume profiles from {RESUMES}")


if __name__ == "__main__":
    main()

