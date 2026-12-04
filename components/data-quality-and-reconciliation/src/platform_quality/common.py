"""Small private SQLite and deterministic JSON utilities, local POSIX scope."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path


class ComponentError(ValueError):
    pass


def canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )


def sha(value):
    return hashlib.sha256(
        value if isinstance(value, bytes) else canonical(value).encode()
    ).hexdigest()


def stamp(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ComponentError("Timezone-aware timestamp required")
    return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def now():
    return stamp(datetime.now(UTC))


def read_json(path, max_bytes=10 * 1024 * 1024):
    with Path(path).open("rb") as handle:
        data = handle.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ComponentError("Input size limit exceeded")
    return json.loads(data)
