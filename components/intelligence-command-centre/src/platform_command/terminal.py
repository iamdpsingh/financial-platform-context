"""Multi-domain v0.2 terminal overview and semantic HTML renderer (CSP script-src 'none')."""

from html import escape

DOMAINS: list[tuple[str, set[int]]] = [
    ("Global Intelligence", set(range(1, 10))),
    ("Economic Intelligence", set(range(10, 16))),
    ("Corporate & Investment", set(range(16, 25))),
    ("Market Intelligence", set(range(25, 33))),
    ("Autonomous Quant Desk", set(range(33, 41))),
    ("Trading & Exchange Infrastructure", set(range(41, 51)) | {79}),
    ("Portfolio & Risk Management", set(range(51, 60)) | {80}),
    ("Research & Simulation Lab", set(range(60, 68))),
    ("Shared Infrastructure", set(range(68, 79))),
]


def domain_for_component(component_id: int) -> str:
    for name, ids in DOMAINS:
        if component_id in ids:
            return name
    return "Other"


def build_terminal_overview(view: dict) -> dict:
    """Group authorized component snapshots by platform domain and summarize v0.2 signals."""
    grouped: dict[str, list[dict]] = {name: [] for name, _ in DOMAINS}
    for item in view.get("components", []):
        dom = domain_for_component(int(item["component_id"]))
        grouped.setdefault(dom, []).append(item)

    domain_summaries = []
    for dom_name, items in grouped.items():
        if not items:
            continue
        counts = {
            label: sum(1 for it in items if it["freshness"] == label)
            for label in ("healthy", "degraded", "unavailable", "stale")
        }
        domain_summaries.append(
            {
                "domain": dom_name,
                "component_count": len(items),
                "counts": counts,
                "components": [
                    {
                        "component_id": it["component_id"],
                        "name": it["name"],
                        "freshness": it["freshness"],
                        "observed_at": it["observed_at"],
                    }
                    for it in items
                ],
            }
        )
    return {
        "schema": "command-centre-v2",
        "principal": view["principal"],
        "observed_at": view["observed_at"],
        "total_visible": len(view.get("components", [])),
        "counts": view["counts"],
        "domains": domain_summaries,
        "mode": "Read-only v0.2 multi-domain terminal; no live order routing",
    }


def terminal_page(overview: dict) -> str:
    """Render an accessible, CSP-compliant multi-domain terminal view."""
    rows_html = []
    for dom in overview["domains"]:
        c = dom["counts"]
        comp_names = ", ".join(
            f"{item['component_id']:02} {item['name']} ({item['freshness']})"
            for item in dom["components"]
        )
        rows_html.append(
            f'<tr><th scope="row">{escape(dom["domain"])}</th>'
            f"<td>{dom['component_count']}</td>"
            f"<td>{c['healthy']} healthy / {c['degraded']} degraded / {c['unavailable']} unavailable / {c['stale']} stale</td>"
            f"<td>{escape(comp_names)}</td></tr>"
        )
    cards = "".join(
        f"<p><strong>{count}</strong> {escape(label.title())}</p>"
        for label, count in overview["counts"].items()
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Terminal overview | Intelligence Command Centre</title>"
        '<link rel="stylesheet" href="/style.css"></head><body>'
        '<a class="skip" href="#terminal">Skip to domain terminal</a>'
        "<header><p>Financial Intelligence Platform · v0.2 Multi-Domain Terminal</p>"
        '<nav aria-label="Primary"><a href="/">Overview</a> · '
        '<a href="/terminal">Terminal</a> · '
        '<a href="/api/view">Authorized JSON</a> · '
        '<a href="/api/v2/overview">Terminal JSON</a></nav></header>'
        '<main><h1 id="terminal" tabindex="-1">Multi-Domain Terminal</h1>'
        f"<p>Signed in as <strong>{escape(overview['principal'])}</strong>. "
        f"Total authorized components: <strong>{overview['total_visible']}</strong>.</p>"
        f'<div class="summary">{cards}</div>'
        '<h2>Domain matrix</h2><div class="table-wrapper" role="region" tabindex="0" aria-labelledby="domain-caption">'
        '<table><caption id="domain-caption">Authorized platform domains and component states</caption>'
        '<thead><tr><th scope="col">Domain</th><th scope="col">Components</th>'
        '<th scope="col">Health breakdown</th><th scope="col">Visible modules</th></tr></thead>'
        f"<tbody>{''.join(rows_html)}</tbody></table></div>"
        f"{'<p>No authorized domain snapshots imported.</p>' if not rows_html else ''}"
        "</main><footer>Owner: Dhruv Pratap Singh · Local v0.2 Terminal · Read-only snapshots; no live order controls.</footer></body></html>"
    )
