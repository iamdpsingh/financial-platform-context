"""Tests for 80-component Command Centre domain grouping, /terminal, and /api/v2/overview."""

import base64
import hashlib
import json
import secrets
import threading
from datetime import UTC, datetime
from urllib import request

from platform_command.common import digest
from platform_command.engine import Centre
from platform_command.terminal import build_terminal_overview, domain_for_component
from platform_command.web import make_server


def test_terminal_80_components_and_endpoints(tmp_path):
    root = tmp_path / "state"
    s = Centre(root)
    now = datetime.now(UTC)
    s.handle(
        {
            "action": "configure",
            "id": "cfg",
            "policies": [{"principal": "analyst", "components": [1, 33, 79, 80]}],
            "max_age_seconds": 300,
        }
    )
    for cid, name in [
        (1, "Global News Intelligence"),
        (33, "Strategy Scout"),
        (79, "RL-Based Market Maker"),
        (80, "Deep Hedging for Options"),
    ]:
        payload = {"status": "ok", "component": cid}
        s.handle(
            {
                "action": "ingest",
                "id": f"ing-{cid}",
                "snapshot": {
                    "component_id": cid,
                    "name": name,
                    "observed_at": now.isoformat(),
                    "status": "healthy",
                    "payload": payload,
                    "source_sha256": digest(payload),
                },
            }
        )

    assert domain_for_component(79) == "Trading & Exchange Infrastructure"
    assert domain_for_component(80) == "Portfolio & Risk Management"
    assert domain_for_component(999) == "Other"

    view = Centre(root, principal="analyst").handle({"action": "view"})
    ov = build_terminal_overview(view)
    assert ov["schema"] == "command-centre-v2"
    assert ov["total_visible"] == 4
    assert len(ov["domains"]) == 4

    token = secrets.token_urlsafe(32)
    server = make_server(root, {"analyst": hashlib.sha256(token.encode()).hexdigest()})
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    auth = "Basic " + base64.b64encode(f"analyst:{token}".encode()).decode()
    try:
        req_json = request.Request(
            f"http://127.0.0.1:{server.server_port}/api/v2/overview",
            headers={"Authorization": auth},
        )
        with request.urlopen(req_json, timeout=3) as resp:  # noqa: S310 — loopback test server
            data = json.loads(resp.read().decode())
            assert resp.status == 200 and data["total_visible"] == 4

        req_html = request.Request(
            f"http://127.0.0.1:{server.server_port}/terminal",
            headers={"Authorization": auth},
        )
        with request.urlopen(req_html, timeout=3) as resp:  # noqa: S310 — loopback test server
            html = resp.read().decode()
            assert resp.status == 200
            assert "Multi-Domain Terminal" in html
            assert "RL-Based Market Maker" in html
            assert "Deep Hedging for Options" in html
    finally:
        server.shutdown()
        server.server_close()
