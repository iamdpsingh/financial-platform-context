import copy

import pytest

from platform_insiders.engine import analyze, parse


def query(**kwargs):
    return {"action": "analyze", "known_at": "2099-01-01T00:00:00Z", **kwargs}


def test_cluster_window_disclosure_amendment(example):
    analyze(example)
    second = copy.deepcopy(example)
    second["meta"]["accession"] = "second"
    second["xml"] = second["xml"].replace(">11<", ">12<").replace("2026-01-02", "2026-01-04")
    analyze(second)
    result = analyze(query(window_days=3, minimum_value="400"))
    assert (
        len(result["clusters"]) == 1
        and result["clusters"][0]["purchase_value"] == "400"
        and len(result["clusters"][0]["transactions"]) == 2
    )
    assert not analyze(query(window_days=2))["clusters"]
    assert not analyze(query(minimum_value="401"))["clusters"]
    assert analyze(query(known_at="2026-01-07T00:00:00Z"))["qualifying_purchases"] == 0
    amendment = copy.deepcopy(second)
    amendment["meta"].update(
        accession="amend", mode="replace", amends="second", available_at="2026-02-01T00:00:00Z"
    )
    amendment["xml"] = amendment["xml"].replace(">P<", ">A<")
    analyze(amendment)
    result = analyze(query())
    assert not result["clusters"] and result["excluded_transactions"] == 1


def test_duplicates_joint_derivative_grants_missing_price(example):
    analyze(example)
    dup = copy.deepcopy(example)
    dup["meta"]["accession"] = "dup"
    analyze(dup)
    assert analyze(query())["qualifying_purchases"] == 1
    joint = copy.deepcopy(example)
    joint["meta"]["accession"] = "joint"
    joint["xml"] = joint["xml"].replace(
        "</reportingOwner>",
        "</reportingOwner><reportingOwner><rptOwnerCik>12</rptOwnerCik></reportingOwner>",
    )
    analyze(joint)
    assert analyze(query())["excluded_transactions"] == 1
    for code in ["A", "S", "M"]:
        assert not parse(example["xml"].replace(">P<", ">" + code + "<"), example["meta"])[0][
            "qualifying"
        ]
    assert (
        parse(
            example["xml"].replace("nonDerivativeTransaction", "derivativeTransaction"),
            example["meta"],
        )
        == []
    )
    no_price = example["xml"].replace(
        "<transactionPricePerShare><value>20</value></transactionPricePerShare>", ""
    )
    assert not parse(no_price, example["meta"])[0]["qualifying"]


def test_bad_documents_and_future_trade(example):
    for raw in [
        "<x/>",
        example["xml"].replace(">4<", ">5<"),
        example["xml"].replace("<issuerCik>1", "<issuerCik>2"),
    ]:
        with pytest.raises(ValueError):
            parse(raw, example["meta"])
    bad = copy.deepcopy(example)
    bad["meta"].update(amends="x", mode="add")
    with pytest.raises(ValueError):
        analyze(bad)
    bad = copy.deepcopy(example)
    bad["xml"] = bad["xml"].replace("2026-01-02", "2026-01-07")
    analyze(bad)
    with pytest.raises(ValueError):
        analyze(query())
    with pytest.raises(ValueError):
        analyze({"action": "bad"})


def test_explicit_price_currency_required(example):
    example.pop("currency")
    with pytest.raises(ValueError):
        analyze(example)
