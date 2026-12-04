import copy

import pytest

from platform_filings.engine import NoRedirect, acquire, analyze, extract


def test_cited_facts_restart_amendment(example):
    first = analyze(example)
    assert first["facts"] == 13
    assert analyze(example)["duplicate"]
    assert analyze({"action": "as-of", "known_at": "2026-01-07T00:00:00Z"})["facts"] == []
    result = analyze({"action": "as-of", "known_at": "2099-01-01T00:00:00Z"})
    revenue = result["facts"][0]
    assert (
        revenue["value"] == "1000"
        and revenue["unit"] == "USD"
        and revenue["context"]["end"] == "2025-12-31"
    )
    assert len(revenue["citation"]["document_sha256"]) == 64
    changed = copy.deepcopy(example)
    changed["meta"].update(
        accession="amended",
        amends="synthetic-a",
        mode="replace",
        available_at="2026-02-01T00:00:00Z",
    )
    changed["xml"] = changed["xml"].replace(">1000<", ">1200<")
    analyze(changed)
    assert (
        analyze({"action": "as-of", "known_at": "2099-01-01T00:00:00Z"})["facts"][0]["value"]
        == "1200"
    )
    with pytest.raises(ValueError):
        analyze({"action": "unknown"})


def test_inline_scale_nil_and_dimensions(example):
    raw = example["xml"].replace(
        "xmlns:gaap=",
        'xmlns:ix="http://www.xbrl.org/2013/inlineXBRL" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:gaap=',
    )
    raw = raw.replace(
        '<gaap:Revenue contextRef="annual" unitRef="usd" decimals="0">1000</gaap:Revenue>',
        '<ix:nonFraction name="gaap:Revenue" contextRef="annual" unitRef="usd" format="ixt:num-dot-decimal" scale="3" sign="-">1,000</ix:nonFraction>',
    )
    raw = raw.replace("<gaap:NetIncome contextRef=", '<gaap:NetIncome xsi:nil="true" contextRef=')
    raw = raw.replace(
        "</xbrli:entity>",
        '<xbrldi:explicitMember dimension="gaap:Geography">US</xbrldi:explicitMember></xbrli:entity>',
    )
    facts = extract(raw, example["meta"])
    assert facts[0]["value"] == "-1000000" and facts[0]["context"]["dimensions"][0]["value"] == "US"
    assert facts[3]["value"] is None
    raw = raw.replace('scale="3"', 'scale="-3"')
    assert extract(raw, example["meta"])[0]["value"] == "-1.000"


@pytest.mark.parametrize(
    "old,new",
    [
        ('contextRef="annual"', 'contextRef="missing"'),
        ('unitRef="usd"', 'unitRef="missing"'),
        ("0001", "0002"),
        ("2025-01-01", "2026-01-01"),
        ("<gaap:Revenue ", '<gaap:Revenue continuedAt="a" '),
        ("<gaap:Revenue ", '<gaap:Revenue format="ixt:unknown" '),
        ("<gaap:Revenue ", '<gaap:Revenue scale="99" '),
        ("<xbrli:measure>iso4217:USD</xbrli:measure>", "<xbrli:divide/>"),
    ],
)
def test_rejects_unresolved_or_unsupported(example, old, new):
    with pytest.raises(ValueError):
        extract(example["xml"].replace(old, new), example["meta"])


def test_duplicate_context_and_unit(example):
    raw = example["xml"]
    context = raw[
        raw.index("<xbrli:context") : raw.index("</xbrli:context>") + len("</xbrli:context>")
    ]
    unit = raw[raw.index("<xbrli:unit") : raw.index("</xbrli:unit>") + len("</xbrli:unit>")]
    for extra in (context, unit):
        with pytest.raises(ValueError):
            extract(raw.replace("</xbrli:xbrl>", extra + "</xbrli:xbrl>"), example["meta"])


def test_acquisition_boundary_and_bounded_response(monkeypatch):
    for url, agent in [
        ("http://www.sec.gov/Archives/edgar/a", "owner@x"),
        ("https://attacker.invalid/Archives/edgar/a", "owner@x"),
        ("https://www.sec.gov/Archives/edgar/a?x=1", "owner@x"),
        ("https://www.sec.gov/Archives/edgar/a", "anonymous"),
    ]:
        with pytest.raises(ValueError):
            acquire(url, agent)

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def read(self, size):
            return b"<x/>"

    class Opener:
        def open(self, request, timeout):
            assert request.headers["User-agent"] == "owner@x" and timeout == 10
            return Response()

    monkeypatch.setattr("platform_filings.engine.build_opener", lambda *a: Opener())
    assert (
        analyze(
            {
                "action": "fetch",
                "url": "https://www.sec.gov/Archives/edgar/a",
                "user_agent": "owner@x",
            }
        )["raw"]
        == "<x/>"
    )
    monkeypatch.setattr(Response, "read", lambda self, size: b"x" * (5 * 1024 * 1024 + 1))
    with pytest.raises(ValueError):
        acquire("https://www.sec.gov/Archives/edgar/a", "owner@x")
    assert NoRedirect().redirect_request(None) is None


def test_malformed_grouped_number_rejected(example):
    raw = (
        example["xml"]
        .replace("<gaap:Revenue ", '<gaap:Revenue format="ixt:num-dot-decimal" ')
        .replace(">1000<", ">1,00<")
    )
    with pytest.raises(ValueError):
        extract(raw, example["meta"])
