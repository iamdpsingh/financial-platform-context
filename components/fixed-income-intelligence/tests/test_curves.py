"""Tests for Nelson-Siegel-Svensson curves, zero bootstrapping, and key-rate durations."""

import numpy as np
import pytest

from platform_bonds.curves import (
    bootstrap_zero_curve,
    fit_nelson_siegel_svensson,
    key_rate_durations,
    nss_zero_rate,
)
from platform_bonds.engine import analyze


def test_nss_bootstrap_and_key_rate_durations():
    maturities = [0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 30.0]
    true_rates = nss_zero_rate(
        np.asarray(maturities),
        beta0=0.045,
        beta1=-0.015,
        beta2=0.02,
        tau1=1.8,
        beta3=-0.01,
        tau2=6.0,
    ).tolist()

    fitted = analyze(
        {
            "action": "fit-nss",
            "maturities": maturities,
            "zero_rates": true_rates,
            "use_svensson": True,
            "eval_tenors": [7.0, 15.0],
        }
    )
    assert fitted["rmse"] < 1e-4
    assert len(fitted["evaluated_rates"]) == 2

    ns_only = fit_nelson_siegel_svensson(maturities[:5], true_rates[:5], use_svensson=False)
    assert ns_only["model"] == "nelson_siegel"
    assert ns_only["rmse"] < 1e-2

    boot = analyze(
        {
            "action": "bootstrap-curve",
            "instruments": [
                {"years": 0.5, "coupon_rate": 0.04, "frequency": 2, "price": 1.0},
                {"years": 1.0, "coupon_rate": 0.042, "frequency": 2, "price": 1.0},
                {"years": 2.0, "coupon_rate": 0.045, "frequency": 2, "price": 1.0},
            ],
        }
    )
    curve = boot["curve"]
    assert len(curve) == 3
    assert all(0.03 < pt["zero_rate"] < 0.06 for pt in curve)

    krd = analyze(
        {
            "action": "key-rate-duration",
            "cash_flows": [
                {"years": 0.5, "amount": 2.25},
                {"years": 1.0, "amount": 2.25},
                {"years": 2.0, "amount": 102.25},
            ],
            "curve": curve,
            "bump_bps": 1.0,
        }
    )
    assert krd["base_price"] > 95.0
    assert 1.8 < krd["total_krd"] < 2.1


def test_bond_curve_validation():
    with pytest.raises(ValueError):
        fit_nelson_siegel_svensson([1.0, 2.0], [0.04, 0.04], use_svensson=True)
    with pytest.raises(ValueError):
        bootstrap_zero_curve([])
    with pytest.raises(ValueError):
        key_rate_durations([], [{"years": 1.0, "zero_rate": 0.04}])
