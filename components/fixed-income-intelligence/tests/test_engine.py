import math

import pytest

from platform_bonds.engine import analyze, priced


def test_par_yield_roundtrip_negative_and_zero_coupon(example):
    result = analyze(example)
    assert (
        result["dirty_price"] == pytest.approx(100)
        and result["accrued_interest"] == 0
        and result["clean_price"] == pytest.approx(100)
    )
    solve = {**example, "clean_price": "100"}
    del solve["yield"]
    assert analyze(solve)["yield"] == pytest.approx(0.05, abs=1e-12)
    example["yield"] = "-.01"
    assert analyze(example)["dirty_price"] > 100
    example["coupon_rate"] = "0"
    example["yield"] = ".1"
    expected = 100 / 1.05**2
    assert analyze(example)["dirty_price"] == pytest.approx(expected)


def test_accrual_and_finite_difference_risk(example):
    example["settlement"] = "2026-04-01"
    result = analyze(example)
    assert result["accrued_interest"] == pytest.approx(2.5 * 90 / 181)
    example["day_count"] = "30E/360"
    assert analyze(example)["accrued_interest"] == pytest.approx(1.25)
    example["day_count"] = "ACT/ACT_regular"
    up = analyze({**example, "yield": ".0501"})["dirty_price"]
    down = analyze({**example, "yield": ".0499"})["dirty_price"]
    base = result["dirty_price"]
    assert result["modified_duration"] == pytest.approx((down - up) / (0.0002 * base), rel=1e-6)
    assert result["convexity"] == pytest.approx(
        (down + up - 2 * base) / (base * 0.0001**2), rel=1e-5
    )
    assert result["dv01"] == pytest.approx((down - up) / 2, rel=1e-6)


def test_curve_log_discount_and_missing_tenor(example):
    example["curve"] = [{"years": "1", "zero_rate": ".05"}, {"years": "2", "zero_rate": ".05"}]
    result = analyze(example)
    expected = 2.5 * math.exp(-0.05 * 181 / 365) + 102.5 * math.exp(-0.05)
    assert result["curve_dirty_price"] == pytest.approx(expected)
    example["curve"] = [{"years": ".25", "zero_rate": ".05"}]
    with pytest.raises(ValueError):
        analyze(example)
    for curve in [[{"years": "0", "zero_rate": ".1"}], [{"years": "1", "zero_rate": ".1"}] * 2]:
        with pytest.raises(ValueError):
            analyze({**example, "curve": curve})


@pytest.mark.parametrize(
    "field,value",
    [
        ("frequency", 3),
        ("settlement", "2027-01-01"),
        ("coupon_dates", ["2026-06-01"]),
        ("coupon_dates", ["2026-07-02"]),
        ("face", "0"),
        ("day_count", "guess"),
        ("yield", "-1.1"),
    ],
)
def test_invalid_schedule_and_domain(example, field, value):
    example[field] = value
    with pytest.raises(ValueError):
        analyze(example)


def test_solver_and_compounding_guards(example):
    with pytest.raises(ValueError):
        analyze({**example, "clean_price": "100"})
    with pytest.raises(ValueError):
        priced(-2, 2, [100], [1])
    with pytest.raises(ValueError):
        priced(float("nan"), 2, [100], [1])
    with pytest.raises(ValueError):
        priced(1e308, 1, [100], [1000])
    request = {**example, "clean_price": "0"}
    del request["yield"]
    with pytest.raises(ValueError):
        analyze(request)
    request["clean_price"] = "1"
    assert analyze(request)["yield"] > 1


def test_long_regular_schedule_yield_solver_does_not_overflow(example):
    example["coupon_dates"] = [
        f"{year}-{month}-01"
        for year in range(2026, 2126)
        for month in ["07", "01"]
        if not (year == 2026 and month == "01")
    ]
    example["coupon_dates"] = sorted(example["coupon_dates"])
    example["coupon_dates"].append("2126-01-01")
    example.pop("yield")
    example["clean_price"] = "100"
    assert analyze(example)["yield"] == pytest.approx(0.05, abs=1e-12)
