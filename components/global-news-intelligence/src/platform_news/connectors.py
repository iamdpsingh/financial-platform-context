"""Live-capable RSS/Atom and GDELT JSON news feed connectors with offline replay."""

import json
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

import defusedxml.ElementTree as ET
import httpx

from .common import digest, stamp, text


def fetch_feed_bytes(
    url: str,
    *,
    replay_path: str | None = None,
    transport=None,
) -> bytes:
    """Fetch RSS/Atom XML or GDELT JSON from public HTTPS (or loopback HTTP) or replay file."""
    if replay_path is not None:
        return Path(replay_path).read_bytes()
    parsed = urlsplit(text(url, 2048))
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise ValueError("Valid feed URL required")
    if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "::1", "localhost"}:
        raise ValueError("Plain HTTP feed URLs are restricted to loopback hosts")
    if parsed.username or parsed.password or parsed.fragment:
        raise ValueError("Embedded credentials and URL fragments are forbidden")
    kwargs = {"follow_redirects": False, "trust_env": False, "timeout": 10.0}
    if transport is not None:
        kwargs["transport"] = transport
    with httpx.Client(**kwargs) as client:
        resp = client.get(url, headers={"User-Agent": "financial-platform-news/0.2"})
        if resp.status_code >= 400:
            raise ValueError(f"Feed HTTP {resp.status_code}")
        return resp.content


def _parse_pub_time(raw: str | None, fallback: str) -> str:
    if not raw:
        return fallback
    raw = raw.strip()
    try:
        return stamp(raw)
    except ValueError:
        pass
    try:
        return stamp(parsedate_to_datetime(raw).astimezone(UTC).isoformat())
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid feed publication time: {raw}") from exc


def normalize_rss_or_atom(
    raw_bytes: bytes,
    *,
    origin: str,
    captured_at: str | None = None,
    entities: list[str] | None = None,
) -> list[dict]:
    """Parse RSS 2.0 or Atom XML bytes into validated Component 01 news journal records."""
    now_iso = stamp(captured_at or datetime.now(UTC).isoformat())
    root = ET.fromstring(raw_bytes)
    records = []
    items = root.findall(".//item")
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = items or root.findall(".//atom:entry", ns) or root.findall(".//entry")
    for idx, node in enumerate(entries):
        if items:
            title = (node.findtext("title") or "").strip()
            link = (node.findtext("link") or f"https://{origin}/item/{idx}").strip()
            guid = (node.findtext("guid") or link).strip()
            body = (node.findtext("description") or title).strip()
            pub = _parse_pub_time(node.findtext("pubDate"), now_iso)
        else:
            title = (
                node.findtext("atom:title", namespaces=ns) or node.findtext("title") or ""
            ).strip()
            guid = (
                node.findtext("atom:id", namespaces=ns) or node.findtext("id") or f"atom-{idx}"
            ).strip()
            link_el = node.find("atom:link", ns)
            if link_el is None:
                link_el = node.find("link")
            link = (
                link_el.attrib.get("href", f"https://{origin}/entry/{idx}")
                if link_el is not None
                else f"https://{origin}/entry/{idx}"
            )
            body = (
                node.findtext("atom:summary", namespaces=ns) or node.findtext("summary") or title
            ).strip()
            pub = _parse_pub_time(
                node.findtext("atom:updated", namespaces=ns)
                or node.findtext("atom:published", namespaces=ns)
                or node.findtext("updated")
                or node.findtext("published"),
                now_iso,
            )
        if not title:
            continue
        avail = max(pub, now_iso)
        story_id = digest(guid.encode())[:24]
        records.append(
            {
                "id": f"{origin}:{story_id}:1",
                "available_at": avail,
                "payload": {
                    "story_id": story_id,
                    "revision": "1",
                    "url": link,
                    "origin": origin,
                    "published_at": pub,
                    "headline": title,
                    "body": body or title,
                    "language": "en",
                    "entities": entities or [origin],
                },
            }
        )
    return records


def normalize_gdelt_json(
    raw_bytes: bytes,
    *,
    captured_at: str | None = None,
    entities: list[str] | None = None,
) -> list[dict]:
    """Parse GDELT Doc 2.0 JSON articles list into Component 01 news journal records."""
    now_iso = stamp(captured_at or datetime.now(UTC).isoformat())
    payload = json.loads(raw_bytes.decode("utf-8"))
    articles = payload.get("articles")
    if not isinstance(articles, list):
        raise ValueError("GDELT JSON payload requires 'articles' list")
    records = []
    for idx, art in enumerate(articles):
        if not isinstance(art, dict) or not art.get("title") or not art.get("url"):
            continue
        origin = str(art.get("domain") or "gdelt")
        seendate = str(art.get("seendate", ""))
        if len(seendate) >= 15 and "T" in seendate:
            # GDELT format: YYYYMMDDTHHMMSSZ
            iso_seen = (
                f"{seendate[0:4]}-{seendate[4:6]}-{seendate[6:8]}T"
                f"{seendate[9:11]}:{seendate[11:13]}:{seendate[13:15]}Z"
            )
            pub = stamp(iso_seen)
        else:
            pub = now_iso
        avail = max(pub, now_iso)
        story_id = digest(art["url"].encode())[:24]
        records.append(
            {
                "id": f"{origin}:{story_id}:{idx}",
                "available_at": avail,
                "payload": {
                    "story_id": story_id,
                    "revision": "1",
                    "url": art["url"],
                    "origin": origin,
                    "published_at": pub,
                    "headline": str(art["title"]),
                    "body": str(art.get("snippet") or art["title"]),
                    "language": "en"
                    if str(art.get("language", "English")).lower().startswith("en")
                    else "other",
                    "entities": entities or [origin],
                },
            }
        )
    return [r for r in records if r["payload"]["language"] == "en"]
