import math

import pytest

from platform_derivatives.engine import analyze, price


def test_reference_prices_parity_and_numerical_greeks(example):
    c = analyze(example)
    v = example["option"]
    put = price({**v, "kind": "put"})
    assert c["price"] == pytest.approx(10.450583572185565) and put["price"] == pytest.approx(
        5.573526022256971
    )
    assert c["price"] - put["price"] == pytest.approx(100 - 100 * math.exp(-0.05))
    h = 0.001
    up = price({**v, "spot": str(100 + h)})["price"]
    down = price({**v, "spot": str(100 - h)})["price"]
    assert c["delta"] == pytest.approx((up - down) / (2 * h), rel=1e-7)
    assert c["gamma"] == pytest.approx((up + down - 2 * c["price"]) / h**2, rel=1e-5)
    vol = 0.0001
    assert c["vega"] == pytest.approx(
        (
            price({**v, "volatility": str(0.2 + vol)})["price"]
            - price({**v, "volatility": str(0.2 - vol)})["price"]
        )
        / (2 * vol),
        rel=1e-6,
    )
    result = analyze({**example, "action": "implied-volatility", "market_price": str(c["price"])})
    assert result["implied_volatility"] == pytest.approx(0.2, abs=1e-12)


def test_boundaries_forward_and_put(example):
    for kind in ["call", "put"]:
        for field in ["years", "volatility"]:
            result = price({**example["option"], field: "0", "kind": kind})
            assert result["price"] >= 0 and result["delta"] is None
    result = analyze(
        {"action": "forward", "spot": "100", "rate": ".05", "carry": "-.02", "years": "1"}
    )
    assert result["forward_price"] == pytest.approx(100 * math.exp(0.03))
    v = {**example["option"], "volatility": "0"}
    assert (
        analyze(
            {"action": "implied-volatility", "option": v, "market_price": str(price(v)["price"])}
        )["implied_volatility"]
        == 0
    )
    p = {**example["option"], "kind": "put"}
    assert analyze(
        {"action": "implied-volatility", "option": p, "market_price": str(price(p)["price"])}
    )["implied_volatility"] == pytest.approx(0.2)


@pytest.mark.parametrize(
    "field,value", [("kind", "american"), ("spot", "0"), ("volatility", "NaN"), ("years", "-1")]
)
def test_invalid_option(example, field, value):
    example["option"][field] = value
    with pytest.raises(ValueError):
        analyze(example)


def test_bad_solver_domain(example):
    for market in ["0", "1000"]:
        with pytest.raises(ValueError):
            analyze({**example, "action": "implied-volatility", "market_price": market})
    example["option"]["years"] = "0"
    with pytest.raises(ValueError):
        analyze({**example, "action": "implied-volatility", "market_price": "1"})
    with pytest.raises(ValueError):
        analyze({**example, "action": "bad"})
