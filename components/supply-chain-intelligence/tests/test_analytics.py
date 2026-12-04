"""Tests for supply-chain NetworkX chokepoints, HHI concentration, and transitive exposure."""

from platform_supply.engine import analyze


def test_supply_network_hhi_chokepoints_and_exposure():
    res = analyze(
        {
            "mode": "network_analytics",
            "companies": ["RAW", "HUB", "OEM1", "OEM2"],
            "source": "RAW",
            "known_at": "2026-06-01T00:00:00Z",
            "effective_at": "2026-06-01T00:00:00Z",
            "links": [
                {
                    "id": "l1",
                    "supplier": "RAW",
                    "customer": "HUB",
                    "input_share": "0.8",
                    "valid_from": "2026-01-01T00:00:00Z",
                    "valid_to": None,
                    "available_at": "2026-01-02T00:00:00Z",
                    "citation": "c1",
                },
                {
                    "id": "l2",
                    "supplier": "HUB",
                    "customer": "OEM1",
                    "input_share": "0.5",
                    "valid_from": "2026-01-01T00:00:00Z",
                    "valid_to": None,
                    "available_at": "2026-01-02T00:00:00Z",
                    "citation": "c2",
                },
                {
                    "id": "l3",
                    "supplier": "HUB",
                    "customer": "OEM2",
                    "input_share": "0.25",
                    "valid_from": "2026-01-01T00:00:00Z",
                    "valid_to": None,
                    "available_at": "2026-01-02T00:00:00Z",
                    "citation": "c3",
                },
            ],
        }
    )
    assert "HUB" in res["chokepoints"]
    assert abs(res["supplier_hhi"]["HUB"] - 0.64) < 1e-9
    assert abs(res["downstream_exposure"]["OEM1"] - 0.40) < 1e-9
    assert abs(res["downstream_exposure"]["OEM2"] - 0.20) < 1e-9
