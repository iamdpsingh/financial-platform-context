"""Cited facts from a deliberately bounded XBRL/iXBRL subset."""

import os
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .common import day, num, obj, precision, rows, stamp, text
from .connectors import (
    extract_exchange_disclosure,
    extract_sec_companyfacts,
    fetch_and_parse_json,
)
from .ledger import Ledger, local, value, xml


def extract(raw, meta):
    tree = xml(raw)
    contexts = {}
    units = {}
    facts = []
    for node in tree.iter():
        kind = local(node.tag)
        if kind == "context":
            key = text(node.attrib.get("id"))
            entity = value(node, "identifier")
            end = value(node, "endDate", False) or value(node, "instant")
            start = value(node, "startDate", False) or None
            day(end)
            if start and day(start) > day(end):
                raise ValueError("Invalid context interval")
            if key in contexts:
                raise ValueError("Duplicate context")
            dimensions = [
                {"dimension": n.attrib.get("dimension"), "value": "".join(n.itertext()).strip()}
                for n in node.iter()
                if local(n.tag) in {"explicitMember", "typedMember"}
            ]
            contexts[key] = {"entity": entity, "start": start, "end": end, "dimensions": dimensions}
        elif kind == "unit":
            measures = [n for n in node.iter() if local(n.tag) == "measure"]
            if len(measures) != 1:
                raise ValueError("Compound units outside v0.1")
            key = text(node.attrib.get("id"))
            if key in units:
                raise ValueError("Duplicate unit")
            units[key] = "".join(measures[0].itertext()).strip().split(":")[-1]
    for index, node in enumerate(tree.iter()):
        if "contextRef" not in node.attrib or local(node.tag) == "nonNumeric":
            continue
        context = contexts.get(node.attrib["contextRef"])
        unit = units.get(node.attrib.get("unitRef"))
        if context is None or unit is None:
            raise ValueError("Unresolved fact context/unit")
        if context["entity"].lstrip("0") != str(meta["entity"]).lstrip("0"):
            raise ValueError("Entity context mismatch")
        if node.attrib.get("continuedAt") or node.attrib.get("escape"):
            raise ValueError("Unsupported continuation")
        if any(local(k) == "nil" and v in {"true", "1"} for k, v in node.attrib.items()):
            amount = None
        else:
            raw_value = "".join(node.itertext()).strip()
            fmt = node.attrib.get("format", "").split(":")[-1]
            if fmt not in {"", "num-dot-decimal"}:
                raise ValueError("Unsupported numeric transformation")
            if fmt == "num-dot-decimal":
                if not re.fullmatch(
                    r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?", raw_value
                ):
                    raise ValueError("Invalid grouped numeric transformation")
                raw_value = raw_value.replace(",", "")
            scale = int(node.attrib.get("scale", "0"))
            if not -12 <= scale <= 12 or node.attrib.get("sign", "") not in {"", "-"}:
                raise ValueError("Invalid scaling/sign")
            amount = str(
                num(raw_value)
                * (10**scale if scale >= 0 else num("1e" + str(scale)))
                * (-1 if node.attrib.get("sign") == "-" else 1)
            )
        facts.append(
            {
                "concept": node.attrib.get("name", node.tag),
                "context": context,
                "unit": unit,
                "value": amount,
                "decimals": node.attrib.get("decimals"),
                "citation": {
                    "accession": meta["accession"],
                    "source_url": meta["source_url"],
                    "element_index": index,
                    "context_ref": node.attrib["contextRef"],
                },
            }
        )
    rows(facts, maximum=10000)
    return facts


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def acquire(url, user_agent):
    parsed = urlsplit(text(url, 2048))
    text(user_agent, 256)
    if (
        parsed.scheme != "https"
        or parsed.netloc not in {"www.sec.gov", "data.sec.gov"}
        or parsed.query
        or parsed.fragment
        or not parsed.path.startswith(("/Archives/edgar/", "/api/xbrl/"))
        or "@" not in user_agent
    ):
        raise ValueError("Explicit SEC HTTPS URL and identifying contact user agent required")
    opener = build_opener(ProxyHandler({}), NoRedirect())
    # One request per invocation. Caller must enforce aggregate SEC rate policy.
    with opener.open(  # noqa: S310 — fixed SEC HTTPS allowlist, no redirects
        Request(url, headers={"User-Agent": user_agent, "Accept-Encoding": "identity"}),  # noqa: S310 — validated SEC URL
        timeout=10,  # noqa: S310 — SEC HTTPS allowlist above
    ) as response:  # noqa: S310 — allowlisted operator SEC HTTPS, no redirects
        body = response.read(5 * 1024 * 1024 + 1)
    if len(body) > 5 * 1024 * 1024:
        raise ValueError("Source size limit")
    return {"source_url": url, "raw": body.decode("utf-8")}


@precision
def analyze(request):
    obj(
        request,
        ["action"],
        [
            "meta",
            "xml",
            "known_at",
            "url",
            "user_agent",
            "replay_path",
            "concepts",
            "payload",
            "exchange",
            "symbol",
        ],
    )
    action = request["action"]
    if action == "fetch":
        return acquire(request["url"], request["user_agent"])
    ledger = Ledger(os.environ.get("FILING_ROOT", ".local/filings"), 17)
    if action == "ingest":
        meta = request["meta"]
        facts = extract(request["xml"], meta)
        result = ledger.ingest(meta, {"xml": request["xml"], "facts": facts})
        return {**result, "facts": len(facts)}
    if action == "ingest-sec-facts":
        payload = request.get("payload") or fetch_and_parse_json(
            request["url"],
            exchange="sec",
            user_agent=request.get(
                "user_agent", "financial-platform-filings/0.2 contact@example.org"
            ),
            replay_path=request.get("replay_path"),
        )
        meta, facts = extract_sec_companyfacts(
            payload,
            source_url=request.get("url", "https://data.sec.gov/api/xbrl/companyfacts/"),
            concepts=request.get("concepts"),
        )
        result = ledger.ingest(meta, {"companyfacts": True, "facts": facts})
        return {**result, "facts": len(facts)}
    if action == "ingest-exchange":
        payload = request.get("payload") or fetch_and_parse_json(
            request["url"],
            exchange=request["exchange"].lower(),
            user_agent=request.get("user_agent", "financial-platform-filings/0.2"),
            replay_path=request.get("replay_path"),
        )
        meta, facts = extract_exchange_disclosure(
            payload,
            exchange=request["exchange"],
            symbol=request["symbol"],
            source_url=request.get("url", "https://www.nseindia.com/api/corporate-disclosures"),
        )
        result = ledger.ingest(meta, {"exchange_disclosure": True, "facts": facts})
        return {**result, "facts": len(facts)}
    if action != "as-of":
        raise ValueError("Unknown action")
    known = ledger.known(stamp(request["known_at"]))
    result = []
    for record in known:
        for fact in record["content"]["facts"]:
            result.append(
                {
                    **fact,
                    "citation": {**fact["citation"], "document_sha256": record["sha256"]},
                    "available_at": record["available_at"],
                    "captured_at": record["captured_at"],
                }
            )
    return {"facts": result, "disclosures": len(known)}
