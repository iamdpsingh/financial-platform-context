"""Loopback-only, read-only semantic HTML/JSON; Basic tokens or live IAM introspection."""

import argparse
import base64
import hashlib
import hmac
import json
import secrets
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import error, request
from urllib.parse import urlsplit

from .common import canonical, read_json, text
from .engine import Centre
from .terminal import build_terminal_overview, terminal_page

CSS = """body{font:1rem/1.6 system-ui,sans-serif;color:#172b3a;background:#f5f7fa;margin:0}header,main,footer{max-inline-size:82rem;margin:auto;padding:1.5rem}header{border-block-end:1px solid #c1ccd4}h1{font-size:2rem;line-height:1.2}a{color:#07578a}a,button{min-block-size:24px}a:focus-visible,summary:focus-visible,.table-wrapper:focus-visible{outline:3px solid #07578a;outline-offset:3px}.skip{position:absolute;inset-inline-start:-10000px}.skip:focus{inset-inline-start:1rem;inset-block-start:1rem;background:white;padding:.5rem}.summary{display:flex;flex-wrap:wrap;gap:1rem}.summary p{padding:1rem;background:white;border:1px solid #c1ccd4;min-inline-size:8rem}.table-wrapper{overflow:auto;max-inline-size:100%;max-block-size:65vh;container-type:inline-size}table{border-collapse:separate;border-spacing:0;inline-size:100%;background:white}caption{text-align:start;padding:1rem;font-weight:600}th,td{padding:1rem;text-align:start;border-block-end:1px solid #d9e1e8;vertical-align:top}thead{position:sticky;inset-block-start:0;z-index:2;background:#e8eff5}tbody th{position:sticky;inset-inline-start:0;background:white;z-index:1}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-inline-size:34rem}summary{cursor:pointer;padding:.3rem}footer{font-size:.9rem}.status{font-weight:700}@container(width < 600px){caption{display:block;inline-size:auto}table,thead,tbody,tr,th,td{display:block}thead{display:none}tr{margin-block-end:1rem;border:1px solid #c1ccd4}tbody th{inset-block-start:0;background:#e8eff5}td:nth-child(2)::before{content:'Health: ';font-weight:700}td:nth-child(3)::before{content:'Observed UTC: ';font-weight:700}td:nth-child(4)::before{content:'Result: ';font-weight:700}}"""


def page(view):
    cells = []
    for item in view["components"]:
        cells.append(
            f'<tr><th scope="row">{item["component_id"]:02} — {escape(item["name"])}</th><td class="status">{escape(item["freshness"].title())}</td><td><time datetime="{escape(item["observed_at"], quote=True)}">{escape(item["observed_at"])}</time></td><td><details><summary>Inspect result for component {item["component_id"]:02}</summary><pre>{escape(json.dumps(item["payload"], indent=2))}</pre></details></td></tr>'
        )
    counts = "".join(
        f"<p><strong>{count}</strong> {escape(label.title())}</p>"
        for label, count in view["counts"].items()
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Component overview | Intelligence Command Centre</title><link rel="stylesheet" href="/style.css"></head><body><a class="skip" href="#overview">Skip to component overview</a><header><p>Financial Intelligence Platform · Local simulation</p><nav aria-label="Primary"><a href="/">Overview</a> · <a href="/terminal">Terminal</a> · <a href="/api/view">Authorized JSON</a> · <a href="/api/v2/overview">Terminal JSON</a></nav></header><main><h1 id="overview" tabindex="-1">Intelligence Command Centre</h1><p>Signed in as <strong>{escape(view["principal"])}</strong>. Read-only snapshots. Stale and unavailable results require attention before use.</p><div class="summary">{counts}</div><h2>Authorized components</h2><div class="table-wrapper" role="region" tabindex="0" aria-labelledby="component-caption"><table><caption id="component-caption">Component health and recorded results</caption><thead><tr><th scope="col">Component</th><th scope="col">Health</th><th scope="col">Observed UTC</th><th scope="col">Result</th></tr></thead><tbody>{"".join(cells)}</tbody></table></div>{"<p>No authorized snapshots have been imported.</p>" if not cells else ""}</main><footer>Owner: Dhruv Pratap Singh · Local v0.1 · Refresh this page to read current imported snapshots. No live order controls.</footer></body></html>"""


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_server(root, auth, port=0, iam_url=None):
    if not isinstance(auth, dict) or not auth:
        raise ValueError("Private principal/token-hash map required")
    for principal, hashed in auth.items():
        text(principal)
        if (
            not isinstance(hashed, str)
            or len(hashed) != 64
            or any(c not in "0123456789abcdef" for c in hashed)
        ):
            raise ValueError("SHA-256 token hashes required")
    if iam_url is not None:
        parsed = urlsplit(iam_url)
        if (
            parsed.scheme != "http"
            or parsed.hostname != "127.0.0.1"
            or parsed.username
            or parsed.password
            or not parsed.port
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Fixed loopback IAM origin required")
        iam_url = iam_url.rstrip("/")
    opener = request.build_opener(NoRedirect())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Never log Authorization, URLs or payloads.

        def send(self, status, body=b"", kind="application/json", extra=None):
            self.send_response(status)
            headers = {
                "Content-Type": kind + "; charset=utf-8",
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Cross-Origin-Resource-Policy": "same-origin",
                "Cross-Origin-Opener-Policy": "same-origin-allow-popups",
                "Permissions-Policy": "camera=(),geolocation=(),microphone=()",
                "Vary": "Sec-Fetch-Dest, Sec-Fetch-Mode, Sec-Fetch-Site",
                "Content-Security-Policy": "default-src 'none'; script-src 'none'; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; require-trusted-types-for 'script'; report-to csp",
                "Reporting-Endpoints": f'csp="http://127.0.0.1:{self.server.server_port}/csp-report"',
                **(extra or {}),
            }
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def boundary(self):
            origin = f"http://127.0.0.1:{self.server.server_port}"
            return (
                self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
                and self.headers.get("Origin", origin) == origin
                and self.headers.get("Sec-Fetch-Site") != "cross-site"
            )

        def record(self, subject, outcome, path):
            Centre(root, principal="owner").handle(
                {
                    "action": "access",
                    "id": secrets.token_hex(16),
                    "subject": subject,
                    "outcome": outcome,
                    "path": path,
                }
            )

        def do_GET(self):
            if not self.boundary():
                self.send(403, b'{"error":"Request denied"}')
                return
            if self.path == "/health":
                self.send(200, b'{"status":"ok","component_id":78}')
                return
            if self.path not in {"/", "/terminal", "/api/view", "/api/v2/overview", "/style.css"}:
                self.send(404, b'{"error":"Unknown resource"}')
                return
            try:
                header = self.headers.get("Authorization", "")
                if not header.startswith("Basic ") or len(header) > 4096:
                    raise ValueError("Authorization required")
                principal, token = (
                    base64.b64decode(header[6:], validate=True).decode().split(":", 1)
                )
                if len(token) < 32 or principal not in auth:
                    raise ValueError("Invalid credentials")
                if iam_url:
                    req = request.Request(  # noqa: S310 — origin restricted to fixed loopback HTTP above
                        iam_url + "/v1/me", headers={"Authorization": "Bearer " + token}
                    )
                    try:
                        with opener.open(req, timeout=2) as response:
                            raw = response.read(65537)
                            if len(raw) > 65536:
                                raise ValueError("Identity response too large")
                            identity = json.loads(raw)
                    except error.HTTPError as exc:
                        if exc.code in {401, 403}:
                            raise ValueError("IAM authorization denied") from exc
                        raise error.URLError("Identity service unavailable") from exc
                    if not isinstance(identity, dict):
                        raise ValueError("Invalid identity response")
                    if identity.get("username") != principal or identity.get("active") is not True:
                        raise ValueError("IAM identity denied")
                elif not hmac.compare_digest(
                    hashlib.sha256(token.encode()).hexdigest(), auth[principal]
                ):
                    raise ValueError("Invalid credentials")
                service = Centre(root, principal=principal)
                view = service.handle({"action": "view"})
                self.record(principal, "allowed", self.path)
                if self.path == "/style.css":
                    self.send(200, CSS.encode(), "text/css")
                elif self.path == "/api/view":
                    self.send(200, canonical(view).encode())
                elif self.path == "/api/v2/overview":
                    self.send(200, canonical(build_terminal_overview(view)).encode())
                elif self.path == "/terminal":
                    self.send(
                        200, terminal_page(build_terminal_overview(view)).encode(), "text/html"
                    )
                else:
                    self.send(200, page(view).encode(), "text/html")
            except (ValueError, KeyError, UnicodeError, error.HTTPError):
                self.record("unknown", "denied", self.path)
                self.send(
                    401,
                    b'{"error":"Authentication or authorization denied"}',
                    extra={
                        "WWW-Authenticate": 'Basic realm="Local Command Centre", charset="UTF-8"'
                    },
                )
            except (OSError, error.URLError, TimeoutError):
                self.record("unknown", "unavailable", self.path)
                self.send(503, b'{"error":"Identity service unavailable"}')

        def do_POST(self):
            if not self.boundary():
                self.send(403, b'{"error":"Request denied"}')
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = -1
            if self.path == "/csp-report" and 0 <= length <= 4096:
                self.rfile.read(length)  # Discard raw reports; never retain secret-bearing samples.
                self.send(204)
                return
            self.send(405, b'{"error":"Read-only service"}')

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description="Read-only loopback command centre")
    parser.add_argument("--root", required=True)
    parser.add_argument("--auth-file", required=True)
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--iam-url")
    args = parser.parse_args()
    path = Path(args.auth_file)
    if path.is_symlink() or path.stat().st_mode & 0o077:
        parser.error("Private non-symlink authentication file required")
    auth = read_json(path)
    server = make_server(args.root, auth, args.port, args.iam_url)
    print(f"Read-only command centre: http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
