"""Load the five reviewed Markdown CV drafts into ResumeProfile records.

Run from the repository root with DATABASE_URL pointing at PostgreSQL:
    .venv/bin/python scripts/seed_resume_profiles.py
"""
from pathlib import Path

from sqlalchemy import select

from app.db import SessionLocal
from app.models import JobSource, ResumeProfile, RoleProfile, SearchProfile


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
    ("Applied AI Engineer", ["AI Engineer", "AI Developer"], 1),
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
    ("Forward Deployed Engineer", ["Forward Deployment", "Forward Deployment Engineer"], 3),
    ("AI Technical Lead", ["Head of AI", "Head of AI/ML"], 3),
    ("Data Scientist", ["Data Science Engineer"], 2),
    ("Data Engineer", ["Data Platform Engineer", "Analytics Engineer"], 2),
]

ROLE_RESUME_SLUGS = {
    "Applied AI Engineer": "ai-engineer",
    "Generative AI Engineer": "ai-engineer",
    "AI/ML Engineer": "ml-engineer",
    "LLM Engineer": "agentic-ai-engineer",
    "Agentic AI Engineer": "agentic-ai-engineer",
    "AI Integration Engineer": "agentic-ai-engineer",
    "Machine Learning Engineer": "ml-engineer",
    "Recommendation Systems Engineer": "ml-engineer",
    "RAG Engineer": "rag-ai-data-engineer",
    "AI Search Engineer": "rag-ai-data-engineer",
    "AI Data Engineer": "rag-ai-data-engineer",
    "AI Platform Engineer": "ai-platform-inference",
    "AI Inference Engineer": "ai-platform-inference",
    "Forward Deployed Engineer": "agentic-ai-engineer",
    "AI Technical Lead": "ai-platform-inference",
    "Data Scientist": "ml-engineer",
    "Data Engineer": "rag-ai-data-engineer",
}

JOB_SOURCES = [
    ("Djinni", "https://djinni.co/jobs/rss/", 1),
    ("DOU", "https://jobs.dou.ua", 1),
    ("LinkedIn", "https://www.linkedin.com/jobs", 1),
    ("robota.ua", "https://robota.ua", 2),
    ("Work.ua", "https://www.work.ua", 2),
]

SEARCH_PROFILES = [
    ("Applied AI / GenAI", ["ai engineer", "applied ai", "generative ai", "genai", "llm", "nlp"], ["support", "sales", "recruiter", "casino", "gambling", "junior"], ["remote", "ukraine", "europe"], ["remote", "hybrid"], 60, "ai-engineer"),
    ("RAG / AI Search", ["rag", "retrieval", "ai search", "semantic search", "vector search", "embeddings"], ["support", "sales", "recruiter", "casino", "gambling", "junior"], ["remote", "ukraine", "europe"], ["remote", "hybrid"], 60, "rag-ai-data-engineer"),
    ("AI Platform / Inference", ["ai platform", "inference", "llm infrastructure", "ml platform", "model serving", "mlops"], ["support", "sales", "recruiter", "casino", "gambling", "junior"], ["remote", "ukraine", "europe"], ["remote", "hybrid"], 60, "ai-platform-inference"),
    ("Machine Learning Engineer", ["machine learning", "ml engineer", "ai/ml", "pytorch", "tensorflow", "scikit-learn"], ["support", "sales", "recruiter", "casino", "gambling", "junior"], ["remote", "ukraine", "europe"], ["remote", "hybrid"], 60, "ml-engineer"),
    ("AI Data Engineer", ["ai data", "data engineer", "data platform", "data pipeline", "airflow", "python sql"], ["support", "sales", "recruiter", "casino", "gambling", "junior"], ["remote", "ukraine", "europe"], ["remote", "hybrid"], 60, "rag-ai-data-engineer"),
]

REQUIRED_CV_HEADINGS = (
    "### Contact Information",
    "### Professional Summary",
    "### Technical Skills",
    "### Professional Experience",
    "### Selected Projects",
    "### Education",
)


def validate_resume_content(filename: str, content: str) -> None:
    missing = [heading for heading in REQUIRED_CV_HEADINGS if heading not in content]
    if missing:
        raise ValueError(f"{filename} is not a complete base CV; missing sections: {', '.join(missing)}")
    if len(content.split()) < 450:
        raise ValueError(f"{filename} is unexpectedly short; refusing to seed an incomplete CV")


def main() -> None:
    with SessionLocal.begin() as db:
        for slug, name, titles, filename in PROFILES:
            content = (RESUMES / filename).read_text(encoding="utf-8")
            validate_resume_content(filename, content)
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
            collection_method = "rss" if name in {"DOU", "Djinni"} else "manual"
            if source is None:
                source_url = "https://jobs.dou.ua/vacancies/feeds/" if name == "DOU" else base_url
                db.add(JobSource(name=name, base_url=source_url, priority=priority, collection_method=collection_method, enabled=True))
            else:
                source.base_url = "https://jobs.dou.ua/vacancies/feeds/" if name == "DOU" else base_url
                source.priority = priority
                source.collection_method = collection_method
                source.enabled = True
        resume_ids = {profile.slug: profile.id for profile in db.scalars(select(ResumeProfile))}
        for title, slug in ROLE_RESUME_SLUGS.items():
            role = db.scalar(select(RoleProfile).where(RoleProfile.canonical_title == title))
            if role is not None:
                role.associated_resume_profile_id = resume_ids.get(slug)
        for name, include, exclude, locations, formats, min_score, resume_slug in SEARCH_PROFILES:
            profile = db.scalar(select(SearchProfile).where(SearchProfile.name == name))
            values = {"include_keywords": include, "exclude_keywords": exclude, "location_keywords": locations, "work_formats": formats, "min_score": min_score, "enabled": True, "resume_profile_id": resume_ids.get(resume_slug)}
            if profile is None:
                db.add(SearchProfile(name=name, **values))
            else:
                for key, value in values.items():
                    setattr(profile, key, value)
    print(f"Loaded {len(PROFILES)} resume profiles, {len(ROLE_PROFILES)} role profiles, {len(SEARCH_PROFILES)} search profiles, and {len(JOB_SOURCES)} job sources")


if __name__ == "__main__":
    main()

