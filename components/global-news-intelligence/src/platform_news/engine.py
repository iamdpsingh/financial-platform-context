"""Cited local news snapshots with conservative syndication and deterministic event tags."""

import os
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .common import digest, obj, precision, rows, stamp, text
from .journal import Journal

TAGS = {
    "policy": {"rate", "central bank", "policy"},
    "conflict": {"war", "attack", "ceasefire"},
    "earnings": {"earnings", "revenue", "profit"},
    "supply": {"shipping", "port", "supply"},
}


def normalized_url(url):
    parsed = urlsplit(text(url, 2048))
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
    ):
        raise ValueError("Public source URL identifier required")
    query = [(k, v) for k, v in parse_qsl(parsed.query) if not k.lower().startswith("utm_")]
    return urlunsplit(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path or "/",
            urlencode(sorted(query)),
            "",
        )
    )


def validate(record):
    obj(record, ["id", "available_at", "payload"])
    p = record["payload"]
    obj(
        p,
        [
            "story_id",
            "revision",
            "url",
            "origin",
            "published_at",
            "headline",
            "body",
            "language",
            "entities",
        ],
    )
    text(p["story_id"])
    text(p["revision"])
    normalized_url(p["url"])
    text(p["origin"])
    text(p["headline"], 1000)
    if (
        p["language"] != "en"
        or not isinstance(p["body"], str)
        or not 1 <= len(p["body"]) <= 30000
        or stamp(p["published_at"]) > stamp(record["available_at"])
    ):
        raise ValueError("Bounded English story and valid availability required")
    for entity in rows(p["entities"], maximum=100, empty=True):
        text(entity)


@precision
def analyze(request):
    obj(request, ["action"], ["records", "known_at", "entity"])
    journal = Journal(os.environ.get("NEWS_ROOT", ".local/news"), 1)
    if request["action"] == "ingest":
        for record in rows(request["records"], maximum=1000):
            validate(record)
        return {"receipts": journal.append(request["records"])}
    if request["action"] != "as-of":
        raise ValueError("Unknown action")
    selected = {}
    for r in journal.known(stamp(request["known_at"])):
        key = r["payload"]["story_id"]
        previous = selected.get(key)
        if previous and stamp(r["available_at"]) == stamp(previous["available_at"]):
            raise ValueError("Ambiguous news correction")
        if previous is None or stamp(r["available_at"]) > stamp(previous["available_at"]):
            selected[key] = r
    groups = {}
    for r in selected.values():
        p = r["payload"]
        if request.get("entity") and request["entity"] not in p["entities"]:
            continue
        body = " ".join(re.findall(r"\w+", p["body"].lower()))
        key = (p["origin"], digest(body.encode()))
        group = groups.setdefault(key, {"representative": r, "citations": [], "tags": []})
        group["citations"].append(
            {
                "id": r["id"],
                "url": normalized_url(p["url"]),
                "sha256": r["sha256"],
                "origin": p["origin"],
            }
        )
        corpus = (p["headline"] + " " + p["body"]).lower()
        group["tags"] = sorted(
            label
            for label, terms in TAGS.items()
            if any(re.search(r"\b" + re.escape(term) + r"\b", corpus) for term in terms)
        )
    return {
        "stories": list(groups.values()),
        "independent_origin_count": len({k[0] for k in groups}),
        "method": "explicit caller entities, deterministic English keywords, exact normalized body+origin dedup; no factuality or global feed completeness claim",
    }
