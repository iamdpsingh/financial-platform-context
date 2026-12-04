"""Deterministic English transcript segmentation and cited lexical signals."""

import re

from .common import digest, obj, precision, rows, text
from .nlp import enrich_transcript_nlp

POSITIVE = {"growth", "improved", "strong", "profitable", "resilient"}
NEGATIVE = {"decline", "loss", "weak", "risk", "uncertain", "challenging"}
HEDGES = {"may", "might", "could", "possibly", "approximately"}
TOPICS = {
    "revenue": {"revenue", "sales"},
    "margin": {"margin", "margins", "profitability"},
    "liquidity": {"cash", "liquidity", "debt"},
    "outlook": {"guidance", "outlook", "forecast"},
}
HEADER = re.compile(r"^([^|:\n]{1,80}) \| (management|analyst|operator) \| (prepared|qa):\s*(.*)$")


def segment(transcript):
    if not isinstance(transcript, str) or not 1 <= len(transcript) <= 1_000_000:
        raise ValueError("Bounded transcript required")
    turns = []
    current = None
    for number, line in enumerate(transcript.splitlines(), 1):
        if not line.strip():
            continue
        match = HEADER.fullmatch(line)
        if match:
            speaker, role, section, content = match.groups()
            current = {
                "speaker": speaker.strip(),
                "role": role,
                "section": section,
                "text": content,
                "line_start": number,
                "line_end": number,
            }
            turns.append(current)
        elif current is not None:
            current["text"] += "\n" + line
            current["line_end"] = number
        else:
            raise ValueError("Unattributed transcript text")
    rows(turns, maximum=2000)
    for turn in turns:
        text(turn["speaker"], 80)
    return turns


def lexical(content):
    tokens = list(re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)?|[.!?;,:]", content))
    words = [m.group().lower() for m in tokens]
    signals = []
    topics = []
    positive = negative = hedges = 0
    for index, (match, word) in enumerate(zip(tokens, words, strict=True)):
        if word in HEDGES:
            hedges += 1
        if word in POSITIVE | NEGATIVE:
            # Restrict negation to three tokens without crossing punctuation.
            preceding = []
            for previous in reversed(words[max(0, index - 3) : index]):
                if previous in ".!?;,:":
                    break
                preceding.append(previous)
            negated = any(
                w in {"not", "no", "never", "without", "isn't", "wasn't", "don't"}
                for w in preceding
            )
            polarity = (1 if word in POSITIVE else -1) * (-1 if negated else 1)
            positive += polarity > 0
            negative += polarity < 0
            signals.append(
                {
                    "token": word,
                    "start": match.start(),
                    "end": match.end(),
                    "polarity": polarity,
                    "negated": negated,
                }
            )
        for topic, terms in TOPICS.items():
            if word in terms:
                topics.append(
                    {"topic": topic, "start": match.start(), "end": match.end(), "token": word}
                )
    count = sum(any(c.isalpha() for c in word) for word in words)
    return {
        "positive": positive,
        "negative": negative,
        "hedges": hedges,
        "word_count": count,
        "net_signal": None if count == 0 else (positive - negative) / count,
        "signals": signals,
        "topics": topics,
    }


@precision
def analyze(request):
    obj(request, ["transcript", "source_id", "language"], ["include_nlp"])
    text(request["source_id"], 2048)
    if request["language"] != "en":
        raise ValueError("Only explicit English supported")
    source = digest(request["transcript"].encode())
    turns = segment(request["transcript"])
    result = []
    for index, turn in enumerate(turns):
        if not turn["text"].strip():
            raise ValueError("Empty speaker turn")
        result.append(
            {
                **turn,
                **lexical(turn["text"]),
                "citation": {
                    "source_id": request["source_id"],
                    "sha256": source,
                    "turn": index,
                    "line_start": turn["line_start"],
                    "line_end": turn["line_end"],
                },
            }
        )
    out = {
        "turns": result,
        "sections_present": sorted({t["section"] for t in turns}),
        "missing_sections": sorted({"prepared", "qa"} - {t["section"] for t in turns}),
        "method": "small original English lexicon v1 with bounded negation; descriptive unvalidated sentiment signals, not claims or recommendations",
    }
    if request.get("include_nlp"):
        out["nlp_summary"] = enrich_transcript_nlp(result)
    return out
