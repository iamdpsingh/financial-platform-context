import copy

import pytest

from platform_holdings.engine import analyze, parse


def query(**kwargs):
    return {
        "action": "analyze",
        "known_at": "2099-01-01T00:00:00Z",
        "from_period": "2025-12-31",
        "to_period": "2026-03-31",
        "issuer_map": {"123456789": "SYN"},
        **kwargs,
    }


def next_report(example, shares="20"):
    new = copy.deepcopy(example)
    new["meta"].update(accession="next", period="2026-03-31", available_at="2026-04-15T00:00:00Z")
    new["xml"] = new["xml"].replace(">10<", ">" + shares + "<")
    return new


def test_split_adjusted_comparison_and_restatement(example):
    analyze(example)
    new = next_report(example)
    analyze(new)
    result = analyze(query(split_factors={"SYN": "2"}))["changes"][0]
    assert result["change"] == "0" and result["quantity"] == "20" and result["value_usd"] == "100"
    amended = copy.deepcopy(new)
    amended["meta"].update(
        accession="amended", amends="next", mode="replace", available_at="2026-05-01T00:00:00Z"
    )
    amended["xml"] = amended["xml"].replace(">20<", ">25<")
    analyze(amended)
    assert analyze(query())["changes"][0]["change"] == "15"
    assert analyze(query(known_at="2026-01-07T00:00:00Z"))["changes"] == []
    assert len(result["citations"]) == 2


def test_unit_addition_partial_and_missing(example):
    assert parse(example["xml"], "USD_thousands")[0]["value_usd"] == "100000"
    analyze(example)
    assert analyze(query())["changes"][0]["status"] == "missing_snapshot"
    new = next_report(example)
    new["complete"] = False
    new["xml"] = new["xml"].replace("123456789", "987654321")
    analyze(new)
    q = query(issuer_map={"123456789": "SYN", "987654321": "OTHER"})
    results = analyze(q)["changes"]
    assert next(x for x in results if x["issuer"] == "SYN")["change"] is None
    addition = copy.deepcopy(new)
    addition["meta"].update(
        accession="add", amends="next", mode="add", available_at="2026-05-01T00:00:00Z"
    )
    analyze(addition)
    assert next(x for x in analyze(q)["changes"] if x["issuer"] == "OTHER")["quantity"] == "40"
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({**q, "from_period": "2026-03-31"})


@pytest.mark.parametrize(
    "old,new",
    [
        ("123456789", "short"),
        (">SH<", ">BAD<"),
        ("<value>100", "<value>-1"),
        ("<infoTable>", "<wrong>"),
    ],
)
def test_invalid_table(example, old, new):
    with pytest.raises(ValueError):
        parse(
            example["xml"].replace(old, new).replace("</infoTable>", "</wrong>")
            if old == "<infoTable>"
            else example["xml"].replace(old, new),
            "USD",
        )


def test_boundary_failures(example):
    with pytest.raises(ValueError):
        parse(example["xml"], "guess")
    with pytest.raises(ValueError):
        parse("<x/>", "USD")
    with pytest.raises(ValueError):
        analyze({**example, "complete": "true"})
    with pytest.raises(ValueError):
        analyze({"action": "bad"})
    analyze(example)
    analyze(next_report(example))
    with pytest.raises(ValueError):
        analyze(query(split_factors={"SYN": "0"}))
    independent = next_report(example)
    independent["meta"]["accession"] = "independent"
    analyze(independent)
    with pytest.raises(ValueError):
        analyze(query())


def test_identity_mapping_and_principal_not_share_split(example):
    example["xml"] = example["xml"].replace(">SH<", ">PRN<")
    analyze(example)
    later = next_report(example, shares="10")
    later["xml"] = later["xml"].replace("123456789", "987654321")
    analyze(later)
    result = analyze(
        query(issuer_map={"123456789": "SYN", "987654321": "SYN"}, split_factors={"SYN": "2"})
    )["changes"][0]
    assert result["quantity_type"] == "PRN" and result["change"] == "0"
