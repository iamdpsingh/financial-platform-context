"""Tests for RSS/Atom and GDELT news feed connectors."""

import json

import httpx
import pytest

from platform_news.connectors import fetch_feed_bytes, normalize_gdelt_json, normalize_rss_or_atom
from platform_news.engine import analyze


def test_rss_and_gdelt_feed_ingestion_and_as_of(tmp_path, monkeypatch):
    monkeypatch.setenv("NEWS_ROOT", str(tmp_path / "news"))
    rss_xml = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <item>
    <title>Central Bank Holds Policy Rate</title>
    <link>https://reuters.example/rates?utm_source=x</link>
    <guid>story-rate-1</guid>
    <pubDate>Thu, 03 Dec 2026 10:00:00 GMT</pubDate>
    <description>Central bank policy rate decision.</description>
  </item>
  <item><title></title></item>
</channel></rss>"""
    rss_file = tmp_path / "feed.xml"
    rss_file.write_text(rss_xml)

    res = analyze(
        {
            "action": "fetch-feed",
            "url": "https://reuters.example/rss",
            "replay_path": str(rss_file),
            "feed_format": "rss",
            "origin": "reuters",
            "entities": ["FED"],
            "captured_at": "2026-12-03T11:00:00Z",
        }
    )
    assert res["ingested"] == 1

    gdelt_payload = {
        "articles": [
            {
                "url": "https://ft.example/shipping-disruption",
                "title": "Port congestion hits shipping",
                "seendate": "20261203T120000Z",
                "domain": "ft.example",
                "language": "English",
            },
            {
                "url": "https://other.example/non-en",
                "title": "Autre",
                "seendate": "20261203T120000Z",
                "domain": "other.example",
                "language": "French",
            },
        ]
    }
    gdelt_file = tmp_path / "gdelt.json"
    gdelt_file.write_text(json.dumps(gdelt_payload))
    g_res = analyze(
        {
            "action": "fetch-feed",
            "url": "https://api.gdeltproject.org/api/v2/doc/doc",
            "replay_path": str(gdelt_file),
            "feed_format": "gdelt",
            "entities": ["SHIP"],
            "captured_at": "2026-12-03T12:30:00Z",
        }
    )
    assert g_res["ingested"] == 1

    as_of = analyze(
        {"action": "as-of", "known_at": res["receipts"][0]["captured_at"], "entity": "FED"}
    )
    assert len(as_of["stories"]) == 1
    assert "policy" in as_of["stories"][0]["tags"]


def test_atom_httpx_transport_and_validation():
    atom_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>atom-99</id>
    <title>Quarterly Earnings Beat</title>
    <link href="https://example.org/q"/>
    <summary>Revenue and profit grew.</summary>
    <updated>2026-12-03T08:00:00Z</updated>
  </entry>
</feed>"""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=atom_xml)

    raw = fetch_feed_bytes(
        "https://example.org/atom.xml",
        transport=httpx.MockTransport(handler),
    )
    recs = normalize_rss_or_atom(raw, origin="example", captured_at="2026-12-03T09:00:00Z")
    assert len(recs) == 1
    assert recs[0]["payload"]["headline"] == "Quarterly Earnings Beat"

    with pytest.raises(ValueError):
        fetch_feed_bytes("http://public.example/rss")
    with pytest.raises(ValueError):
        normalize_gdelt_json(b"{}")
