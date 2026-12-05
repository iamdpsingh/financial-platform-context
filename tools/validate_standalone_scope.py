#!/usr/bin/env python3
"""Validate first-class 84-95 scope/registry/roadmap membership and standalone plans."""

import json
import re
from pathlib import Path


def validate(root):
    errors = []
    data = json.loads((root / "standalone-fintech-projects.json").read_text())
    entries = data["projects"]
    expected = set(range(84, 96))
    if (
        data["scope_component_count"] != 95
        or len(entries) != 12
        or {p["id"] for p in entries} != expected
    ):
        errors.append("Exactly twelve formal standalone fintech entries 84-95 required")
    if len({p["alias"] for p in entries}) != 12 or len({p["repository"] for p in entries}) != 12:
        errors.append("Standalone aliases/repositories must be unique")
    scope = (root / "MASTER_SCOPE.md").read_text()
    registry = (root / "COMPONENT_REGISTRY.md").read_text()
    roadmap = (root / "ROADMAP.md").read_text()
    plan = (root / "docs/planning/standalone-fintech-projects.md").read_text()
    for name, text in [("MASTER_SCOPE.md", scope), ("COMPONENT_REGISTRY.md", registry)]:
        ids = [int(x) for x in re.findall(r"^\|\s*(\d{1,2})\s*\|", text, re.M)]
        if sorted(ids) != list(range(1, 96)):
            errors.append(name + ": primary rows must contain 01-95 exactly once")
    for p in entries:
        if (
            "arthaventure-" in p["repository_name"]
            or p["repository"] != "https://github.com/iamdpsingh/" + p["repository_name"]
        ):
            errors.append(str(p["id"]) + ": neutral verified repository mapping required")
        if f"### {p['id']}. {p['name']}" not in roadmap or f"## {p['id']}\n" not in plan:
            errors.append(str(p["id"]) + ": missing first-class roadmap/full-plan entry")
        if p["alias"] not in scope or p["alias"] not in registry:
            errors.append(str(p["id"]) + ": legacy alias must remain traceable")
    if len(json.loads((root / "components.json").read_text())) != 80:
        errors.append("Do not mix standalone repositories into original 80-folder source catalog")
    return errors


if __name__ == "__main__":
    issues = validate(Path(__file__).resolve().parents[1])
    print(
        json.dumps(
            {
                "status": "FAIL" if issues else "PASS",
                "scope": 95,
                "standalone_fintech": 12,
                "errors": issues,
            },
            indent=2,
        )
    )
    raise SystemExit(bool(issues))
