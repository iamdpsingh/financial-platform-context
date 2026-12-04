"""TF-IDF keyphrase extraction, Q&A vs prepared-remarks shift, and uncertainty lexical density."""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

UNCERTAINTY_WORDS = {
    "may",
    "might",
    "could",
    "possibly",
    "uncertain",
    "uncertainty",
    "volatile",
    "volatility",
    "risk",
    "risks",
    "contingent",
    "pending",
    "approximate",
    "approximately",
}


def enrich_transcript_nlp(turns: list[dict]) -> dict:
    """Compute TF-IDF key terms, prepared-vs-Q&A semantic similarity, and sentiment shift."""
    if not turns:
        return {
            "prepared_qa_cosine_similarity": None,
            "qa_minus_prepared_net_signal": None,
            "turn_nlp": [],
        }

    texts = [t["text"] for t in turns]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=500)
    tfidf = vec.fit_transform(texts)
    vocab = np.asarray(vec.get_feature_names_out())

    turn_nlp = []
    for idx, t in enumerate(turns):
        row = tfidf[idx].toarray().ravel()
        top_idx = np.argsort(row)[::-1][:3]
        key_terms = [str(vocab[i]) for i in top_idx if row[i] > 0]
        words = [w.strip(".,!?;:\"'()").lower() for w in t["text"].split()]
        words = [w for w in words if w]
        uncert = sum(1 for w in words if w in UNCERTAINTY_WORDS)
        turn_nlp.append(
            {
                "turn_index": idx,
                "key_terms": key_terms,
                "uncertainty_count": uncert,
                "uncertainty_density": float(uncert / len(words)) if words else 0.0,
            }
        )

    prep_texts = [t["text"] for t in turns if t["section"] == "prepared"]
    qa_texts = [t["text"] for t in turns if t["section"] == "qa"]
    sim = None
    if prep_texts and qa_texts:
        prep_vec = np.asarray(vec.transform([" ".join(prep_texts)]).toarray())
        qa_vec = np.asarray(vec.transform([" ".join(qa_texts)]).toarray())
        sim = float(cosine_similarity(prep_vec, qa_vec)[0, 0])

    prep_signals = [
        t["net_signal"] for t in turns if t["section"] == "prepared" and t["net_signal"] is not None
    ]
    qa_signals = [
        t["net_signal"] for t in turns if t["section"] == "qa" and t["net_signal"] is not None
    ]
    shift = None
    if prep_signals and qa_signals:
        shift = float(np.mean(qa_signals) - np.mean(prep_signals))

    return {
        "prepared_qa_cosine_similarity": sim,
        "qa_minus_prepared_net_signal": shift,
        "turn_nlp": turn_nlp,
    }
