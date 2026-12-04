"""Tests for spectral contagion radius and Leontief inverse shock multipliers."""

import pytest

from platform_contagion.analytics import spectral_contagion_analysis
from platform_contagion.engine import analyze


def test_spectral_contagion_and_leontief():
    res = analyze(
        {
            "mode": "spectral",
            "countries": ["US", "EU", "JP"],
            "damping": "0.5",
            "shock": {"US": "100", "EU": "0", "JP": "0"},
            "links": [
                {"from": "US", "to": "EU", "weight": "0.6", "citation": "l1"},
                {"from": "EU", "to": "JP", "weight": "0.4", "citation": "l2"},
            ],
        }
    )
    assert res["spectral_radius"] < 1.0
    # US=100, EU=0.5*0.6*100=30, JP=0.5*0.4*30=6
    assert abs(res["steady_state_exposure"]["US"] - 100.0) < 1e-9
    assert abs(res["steady_state_exposure"]["EU"] - 30.0) < 1e-9
    assert abs(res["steady_state_exposure"]["JP"] - 6.0) < 1e-9

    with pytest.raises(ValueError):
        spectral_contagion_analysis(["A", "B"], [], {"A": 1}, damping=1.0)
    with pytest.raises(ValueError):
        spectral_contagion_analysis(
            ["A", "B"], [{"from": "A", "to": "B", "weight": "1.2"}], {"A": 1}, damping=0.5
        )
