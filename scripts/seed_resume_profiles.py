"""Load the five reviewed Markdown CV drafts into ResumeProfile records.

Run from the repository root with DATABASE_URL pointing at PostgreSQL:
    .venv/bin/python scripts/seed_resume_profiles.py
"""
from pathlib import Path

from sqlalchemy import select

from app.db import SessionLocal
from app.models import JobSource, ResumeProfile, RoleProfile


ROOT = Path(__file__).resolve().parents[1]
RESUMES = ROOT / "docs" / "resumes"

PROFILES = [
    ("ai-engineer", "AI Engineer", ["Applied AI Engineer", "Generative AI Engineer"], "CV_AI_Engineer.md"),
    ("agentic-ai-engineer", "Agentic AI Engineer", ["Agentic AI Engineer", "LLM Engineer", "AI Integration Engineer"], "CV_Agentic_AI_Engineer.md"),
    ("ml-engineer", "Machine Learning Engineer", ["Machine Learning Engineer", "Applied ML Engineer", "AI/ML Engineer"], "CV_ML_Engineer.md"),
    ("rag-ai-data-engineer", "RAG / AI Data Engineer", ["RAG Engineer", "AI Search Engineer", "AI Data Engineer"], "CV_RAG_AI_Data_Engineer.md"),
    ("ai-platform-inference", "AI Platform / Inference Engineer", ["AI Platform Engineer", "AI Inference Engineer", "LLM Infrastructure Engineer"], "CV_AI_Platform_Inference.md"),
]

ROLE_PROFILES = [
    ("Applied AI Engineer", ["AI Engineer"], 1),
    ("Generative AI Engineer", ["GenAI Engineer"], 1),
    ("AI/ML Engineer", ["AI ML Engineer"], 1),
    ("LLM Engineer", [], 1),
    ("Agentic AI Engineer", ["AI Agent Engineer"], 1),
    ("AI Integration Engineer", [], 1),
    ("Machine Learning Engineer", ["ML Engineer"], 1),
    ("Recommendation Systems Engineer", ["Recommender Systems Engineer"], 2),
    ("RAG Engineer", [], 2),
    ("AI Search Engineer", [], 2),
    ("AI Data Engineer", [], 2),
    ("AI Platform Engineer", [], 2),
    ("AI Inference Engineer", [], 2),
    ("Forward Deployed Engineer", [], 3),
    ("AI Technical Lead", [], 3),
]

JOB_SOURCES = [
    ("Djinni", "https://djinni.co", 1),
    ("DOU", "https://jobs.dou.ua", 1),
    ("LinkedIn", "https://www.linkedin.com/jobs", 1),
    ("robota.ua", "https://robota.ua", 2),
    ("Work.ua", "https://www.work.ua", 2),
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
        for title, aliases, priority in ROLE_PROFILES:
            role = db.scalar(select(RoleProfile).where(RoleProfile.canonical_title == title))
            if role is None:
                db.add(RoleProfile(canonical_title=title, aliases=aliases, priority=priority, enabled=True))
        for name, base_url, priority in JOB_SOURCES:
            source = db.scalar(select(JobSource).where(JobSource.name == name))
            if source is None:
                collection_method = "rss" if name == "DOU" else "manual"
                source_url = "https://jobs.dou.ua/vacancies/feeds/" if name == "DOU" else base_url
                db.add(JobSource(name=name, base_url=source_url, priority=priority, collection_method=collection_method, enabled=True))
    print(f"Loaded {len(PROFILES)} resume profiles, {len(ROLE_PROFILES)} role profiles, and {len(JOB_SOURCES)} job sources")


if __name__ == "__main__":
    main()

