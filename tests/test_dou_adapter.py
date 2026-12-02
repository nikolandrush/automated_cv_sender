from app.sources.dou import DOUAdapter


RSS_FIXTURE = """<?xml version="1.0"?><rss><channel><item>
<title>Senior AI Engineer в Example AI</title>
<link>https://jobs.dou.ua/companies/example/vacancies/123456/</link>
<description>Python and PostgreSQL role</description>
<pubDate>Tue, 02 Dec 2026 10:00:00 +0200</pubDate>
</item></channel></rss>"""


def test_dou_rss_adapter_parses_public_feed_item() -> None:
    postings = DOUAdapter().parse_many(RSS_FIXTURE, "https://jobs.dou.ua/vacancies/feeds/")
    assert len(postings) == 1
    posting = postings[0]
    assert posting.platform == "dou"
    assert posting.company_name == "Example AI"
    assert posting.role_title == "Senior AI Engineer в Example AI"
    assert posting.external_job_id == "123456"
    assert posting.application_url == posting.posting_url

