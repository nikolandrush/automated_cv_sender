from app.sources.dou import DOUAdapter, split_dou_title


RSS_FIXTURE = """<?xml version="1.0"?><rss><channel><item>
<title>Senior AI Engineer в Example AI</title>
<link>https://jobs.dou.ua/companies/example/vacancies/123456/</link>
<description>Python and PostgreSQL role</description>
<pubDate>Tue, 02 Dec 2026 10:00:00 +0200</pubDate>
</item></channel></rss>"""

RSS_WITH_LOCATION = """<?xml version="1.0"?><rss><channel><item>
<title>Middle AI Engineer в Acme, до $4000, Київ, віддалено</title>
<link>https://jobs.dou.ua/companies/acme/vacancies/987654/?utm_source=jobsrss</link>
<description>&lt;p&gt;Build &lt;strong&gt;RAG&lt;/strong&gt; systems&lt;/p&gt;</description>
</item></channel></rss>"""


def test_dou_rss_adapter_parses_public_feed_item() -> None:
    postings = DOUAdapter().parse_many(RSS_FIXTURE, "https://jobs.dou.ua/vacancies/feeds/")
    assert len(postings) == 1
    posting = postings[0]
    assert posting.platform == "dou"
    assert posting.company_name == "Example AI"
    assert posting.role_title == "Senior AI Engineer"
    assert posting.external_job_id == "123456"
    assert posting.application_url == posting.posting_url


def test_dou_title_splits_company_salary_location_and_format() -> None:
    role, company, location, work_format = split_dou_title("Middle AI Engineer в Acme, до $4000, Київ, віддалено")
    assert role == "Middle AI Engineer"
    assert company == "Acme"
    assert location == "Київ"
    assert work_format == "remote"


def test_dou_adapter_strips_html_and_uses_the_job_id_from_the_path() -> None:
    posting = DOUAdapter().parse_many(RSS_WITH_LOCATION, "https://jobs.dou.ua/vacancies/feeds/")[0]
    assert posting.external_job_id == "987654"
    assert posting.company_name == "Acme"
    assert posting.location == "Київ"
    assert posting.work_format == "remote"
    assert posting.description == "Build RAG systems"
