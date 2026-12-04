"""Reproducible cited Markdown from explicit facts and allowlisted arithmetic."""

import re

from .common import digest, num, obj, precision, rows, stamp, text


def escape(value):
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "\\|")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


@precision
def analyze(request):
    obj(request, ["title", "known_at", "facts", "calculations"])
    title = text(request["title"], 200)
    known = stamp(request["known_at"])
    facts = {}
    lines = [
        "# " + escape(title),
        "",
        "As of " + known,
        "",
        "| Fact | Value | Unit | Evidence |",
        "| --- | --- | --- | --- |",
    ]
    for fact in rows(request["facts"], maximum=500):
        obj(
            fact,
            ["id", "label", "kind", "value", "unit", "available_at", "citation", "source_text"],
        )
        identity = text(fact["id"])
        text(fact["label"])
        text(fact["unit"])
        text(fact["citation"], 2048)
        text(fact["source_text"], 10000)
        if identity in facts or stamp(fact["available_at"]) > known:
            raise ValueError("Unique known report facts required")
        if fact["kind"] == "numeric":
            value = num(fact["value"])
            if not any(
                num(match.group()) == value
                for match in re.finditer(
                    r"(?<![\w.])[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?(?![\w.])",
                    fact["source_text"],
                )
            ):
                raise ValueError("Report number not present as a complete source token")
        elif fact["kind"] == "quote":
            if not isinstance(fact["value"], str) or fact["value"] not in fact["source_text"]:
                raise ValueError("Unsupported report quote")
        else:
            raise ValueError("Unsupported fact type")
        facts[identity] = fact
        lines.append(
            f"| {escape(fact['label'])} | {escape(fact['value'])} | {escape(fact['unit'])} | {escape(fact['citation'])} |"
        )
    values = {}
    used = set(facts)
    for calculation in rows(request["calculations"], maximum=200, empty=True):
        obj(calculation, ["id", "operation", "inputs", "unit"])
        identity = text(calculation["id"])
        text(calculation["unit"])
        inputs = rows(calculation["inputs"], maximum=20)
        if identity in used:
            raise ValueError("Duplicate calculated fact")
        used.add(identity)
        operands = []
        units = []
        citations = []
        for source in inputs:
            if source in values:
                operands.append(values[source]["number"])
                units.append(values[source]["unit"])
                citations.extend(values[source]["citations"])
            else:
                fact = facts[source]
                if fact["kind"] != "numeric":
                    raise ValueError("Numeric calculation input required")
                operands.append(num(fact["value"]))
                units.append(fact["unit"])
                citations.append(fact["citation"])
        op = calculation["operation"]
        if op in {"sum", "difference"}:
            if (
                len(set(units)) != 1
                or calculation["unit"] != units[0]
                or op == "difference"
                and len(operands) != 2
            ):
                raise ValueError("Consistent additive units required")
            result = sum(operands, num("0")) if op == "sum" else operands[0] - operands[1]
        elif op == "ratio":
            if (
                len(operands) != 2
                or operands[1] == 0
                or units[0] != units[1]
                or calculation["unit"] != "ratio"
            ):
                raise ValueError("Compatible nonzero-denominator ratio required")
            result = operands[0] / operands[1]
        else:
            raise ValueError("Unsupported report formula; no eval")
        values[identity] = {
            "number": result,
            "unit": calculation["unit"],
            "citations": sorted(set(citations)),
        }
        lines.append(
            f"| {escape(identity)} | {escape(str(result))} | {escape(calculation['unit'])} | {escape('; '.join(sorted(set(citations))))} |"
        )
    markdown = "\n".join(lines) + "\n"
    return {
        "markdown": markdown,
        "sha256": digest(markdown.encode()),
        "calculated_facts": {
            k: {"value": str(v["number"]), "unit": v["unit"], "citations": v["citations"]}
            for k, v in values.items()
        },
        "limitations": "explicit template/facts/formulas only; no unsupported generated numeric claims or autonomous source verification",
    }
