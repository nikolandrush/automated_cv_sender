from app.sources.djinni import DjinniAdapter


RSS_FIXTURE = """<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel>
  <item>
    <title>Senior Python Engineer</title>
    <link>https://djinni.co/jobs/860749-senior-python-engineer/</link>
    <description>&lt;p&gt;Build &lt;strong&gt;reliable&lt;/strong&gt; services with Python and PostgreSQL.&lt;/p&gt;</description>
    <pubDate>Wed, 02 Dec 2026 12:39:41 +0200</pubDate>
    <guid>https://djinni.co/jobs/860749-senior-python-engineer/</guid>
    <category>Python</category>
  </item>
</channel></rss>"""


def test_djinni_rss_adapter_parses_public_feed_item() -> None:
    postings = DjinniAdapter().parse_many(RSS_FIXTURE, "https://djinni.co/jobs/rss/")

    assert len(postings) == 1
    posting = postings[0]
    assert posting.platform == "djinni"
    assert posting.external_job_id == "860749"
    assert posting.company_name == "Unknown company"
    assert posting.description == "Build reliable services with Python and PostgreSQL."
    assert posting.application_url == posting.posting_url
