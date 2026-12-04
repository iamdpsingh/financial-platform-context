import base64
import hashlib
import json
import secrets
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import error, request

import pytest

from platform_command.common import digest
from platform_command.engine import Centre
from platform_command.web import NoRedirect, make_server, page


def basic(user, token):
    return "Basic " + base64.b64encode(f"{user}:{token}".encode()).decode()


def http(server, path="/", auth=None, method="GET", headers=None, data=None):
    req = request.Request(
        f"http://127.0.0.1:{server.server_port}" + path,
        data=data,
        method=method,
        headers={**({"Authorization": auth} if auth else {}), **(headers or {})},
    )
    try:
        with request.urlopen(req, timeout=3) as response:  # noqa: S310 — fixed ephemeral loopback server
            return response.status, response.read(), response.headers  # noqa: S310 — explicit ephemeral loopback test server
    except error.HTTPError as exc:
        return exc.code, exc.read(), exc.headers


def prepare(root):
    s = Centre(root)
    now = datetime.now(UTC)
    s.handle(
        {
            "action": "configure",
            "id": "config",
            "policies": [{"principal": "reader", "components": [62]}],
            "max_age_seconds": 60,
        }
    )
    for n, name, payload, status, at in [
        (62, "<img onerror=bad>", {"text": "<script>bad</script>"}, "healthy", now),
        (75, "Hidden IAM", {"secret": "never-visible"}, "healthy", now),
        (63, "Stress", "1765", "unavailable", now - timedelta(minutes=5)),
    ]:
        s.handle(
            {
                "action": "ingest",
                "id": str(n),
                "snapshot": {
                    "component_id": n,
                    "name": name,
                    "payload": payload,
                    "status": status,
                    "observed_at": at.isoformat(),
                    "source_sha256": digest(payload),
                },
            }
        )
    return s


def test_real_http_readonly_isolation_security_headers_escape_and_outages(tmp_path):
    root = tmp_path / "state"
    prepare(root)
    token = secrets.token_urlsafe(32)
    server = make_server(root, {"reader": hashlib.sha256(token.encode()).hexdigest()})
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        auth = basic("reader", token)
        status, body, headers = http(server, auth=auth)
        assert status == 200
        html = body.decode()
        assert (
            "&lt;script&gt;bad&lt;/script&gt;" in html
            and "never-visible" not in html
            and "<img onerror=bad>" not in html
        )
        for markup in [
            '<html lang="en">',
            "<main>",
            "<caption",
            'scope="col"',
            'scope="row"',
            'tabindex="0"',
            "Skip to component overview",
            "/style.css",
        ]:
            assert markup in html
        assert (
            headers["Cache-Control"] == "no-store"
            and "frame-ancestors 'none'" in headers["Content-Security-Policy"]
            and headers["X-Content-Type-Options"] == "nosniff"
        )
        assert http(server, "/style.css", auth)[0] == 200
        status, body, _ = http(server, "/api/view", auth)
        view = json.loads(body)
        assert status == 200 and len(view["components"]) == 1 and view["principal"] == "reader"
        for authentication in [
            None,
            "Basic !!",
            basic("unknown", token),
            basic("reader", "too-short"),
            basic("reader", "wrong" * 10),
        ]:
            assert http(server, auth=authentication)[0] == 401
        assert http(server, "/unknown", auth)[0] == 404
        assert http(server, "/health")[0] == 200
        assert http(server, auth=auth, headers={"Origin": "https://evil.test"})[0] == 403
        assert http(server, auth=auth, headers={"Sec-Fetch-Site": "cross-site"})[0] == 403
        assert http(server, auth=auth, headers={"Host": "evil.test"})[0] == 403
        assert http(server, auth=auth, method="POST", data=b"x")[0] == 405
        assert (
            http(server, "/csp-report", method="POST", data=b'{"secret":"not-retained"}')[0] == 204
        )
        assert (
            http(
                server,
                "/csp-report",
                method="POST",
                headers={"Origin": "https://evil.test"},
                data=b"x",
            )[0]
            == 403
        )
        assert (
            http(server, "/csp-report", method="POST", headers={"Content-Length": "bad"}, data=b"")[
                0
            ]
            == 405
        )
        events = Centre(root).handle({"action": "snapshot"})["state"]["events"]
        assert any(e["outcome"] == "allowed" for e in events) and any(
            e["outcome"] == "denied" for e in events
        )
        assert "not-retained" not in str(events)
        empty = page({"principal": "reader", "components": [], "counts": {}})
        assert "No authorized snapshots" in empty
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_iam_connector_fails_closed_and_never_follows_redirect(tmp_path):
    root = tmp_path / "state"
    prepare(root)
    token = secrets.token_urlsafe(32)
    mode = ["ok"]

    class IdentityFixture(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if mode[0] == "redirect":
                self.send_response(302)
                self.send_header("Location", "https://evil.test")
                self.end_headers()
                return
            if mode[0] == "denied":
                self.send_response(401)
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"username": "reader", "active": mode[0] == "ok"}).encode())

    iam = ThreadingHTTPServer(("127.0.0.1", 0), IdentityFixture)
    it = threading.Thread(target=iam.serve_forever, daemon=True)
    it.start()
    server = make_server(root, {"reader": "0" * 64}, iam_url=f"http://127.0.0.1:{iam.server_port}")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        auth = basic("reader", token)
        assert http(server, auth=auth)[0] == 200
        mode[0] = "inactive"
        assert http(server, auth=auth)[0] == 401
        mode[0] = "denied"
        assert http(server, auth=auth)[0] == 401
        mode[0] = "redirect"
        assert http(server, auth=auth)[0] == 503
        iam.shutdown()
        iam.server_close()
        it.join(timeout=2)
        assert http(server, auth=auth)[0] == 503
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    assert NoRedirect().redirect_request(None, None, None, None, None, None) is None


@pytest.mark.parametrize(
    "auth,url",
    [
        ({}, None),
        ({"reader": "bad"}, None),
        ({"reader": "0" * 64}, "https://evil.test"),
        ({"reader": "0" * 64}, "http://127.0.0.1:80/?secret=x"),
    ],
)
def test_invalid_server_configuration_rejected(tmp_path, auth, url):
    with pytest.raises(ValueError):
        make_server(tmp_path / "state", auth, iam_url=url)
