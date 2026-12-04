"""Tests for TF-IDF key terms, Q&A vs prepared similarity, and uncertainty density."""

from platform_transcripts.engine import analyze
from platform_transcripts.nlp import enrich_transcript_nlp


def test_transcript_nlp_enrichment():
    transcript = (
        "CEO | management | prepared: Strong revenue growth and profitable margin expansion.\n"
        "Analyst | analyst | qa: Could volatile macro risks impact margin outlook?\n"
        "CEO | management | qa: Demand may possibly be uncertain in the near term."
    )
    res = analyze(
        {
            "transcript": transcript,
            "source_id": "call-2026Q3",
            "language": "en",
            "include_nlp": True,
        }
    )
    nlp = res["nlp_summary"]
    assert nlp["prepared_qa_cosine_similarity"] is not None
    assert nlp["qa_minus_prepared_net_signal"] is not None
    assert nlp["qa_minus_prepared_net_signal"] < 0
    assert len(nlp["turn_nlp"]) == 3
    assert nlp["turn_nlp"][2]["uncertainty_count"] >= 2

    empty = enrich_transcript_nlp([])
    assert empty["turn_nlp"] == []
