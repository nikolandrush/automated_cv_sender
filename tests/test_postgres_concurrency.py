import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.ingestion import ingest_posting
from app.db import Base
from app.models import Company, Vacancy, VacancyPosting
from app.sources.base import ParsedPosting


POSTGRES_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not POSTGRES_URL, reason="TEST_DATABASE_URL is not configured")


def test_concurrent_same_posting_creates_one_identity() -> None:
    engine = create_engine(POSTGRES_URL, pool_pre_ping=True)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    marker = uuid4().hex
    parsed = ParsedPosting(
        platform="concurrency-test",
        company_name=f"Concurrent Company {marker}",
        role_title="Senior AI Engineer",
        posting_url=f"https://example.test/jobs/{marker}",
        external_job_id=marker,
    )

    def worker() -> tuple[int, int, str]:
        with Session() as db:
            vacancy, posting, match_type, _ = ingest_posting(parsed, db)
            return vacancy.id, posting.id, match_type

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))

    with Session() as db:
        companies = db.scalar(select(func.count(Company.id)).where(Company.normalized_name == parsed.company_name.casefold()))
        vacancies = db.scalar(select(func.count(Vacancy.id)).join(Company).where(Company.normalized_name == parsed.company_name.casefold()))
        postings = db.scalar(select(func.count(VacancyPosting.id)).where(VacancyPosting.platform == parsed.platform, VacancyPosting.external_job_id == marker))

    assert len({item[1] for item in results}) == 1
    assert companies == 1
    assert vacancies == 1
    assert postings == 1
