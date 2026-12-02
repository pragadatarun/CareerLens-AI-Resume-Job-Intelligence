"""TF-IDF + Cosine Similarity baseline comparator using Scikit-learn."""

from __future__ import annotations

from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass(frozen=True)
class TfidfComparisonResult:
    """Result from the classical keyword-based TF-IDF baseline."""

    document_similarity_pct: float
    raw_cosine: float
    shared_top_terms: list[str]
    missed_jd_terms: list[str]


def compute_tfidf_baseline(resume_text: str, jd_text: str, top_k: int = 10) -> TfidfComparisonResult:
    """Compute TF-IDF cosine similarity and top overlapping/missing terms."""
    clean_res = (resume_text or "").strip()
    clean_jd = (jd_text or "").strip()
    if not clean_res or not clean_jd:
        return TfidfComparisonResult(0.0, 0.0, [], [])

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=3000,
        sublinear_tf=True,
    )
    try:
        matrix = vectorizer.fit_transform([clean_res, clean_jd])
    except ValueError:
        return TfidfComparisonResult(0.0, 0.0, [], [])

    raw_cos = float(cosine_similarity(matrix[0:1], matrix[1:2])[0, 0])
    raw_cos = max(0.0, min(1.0, raw_cos))

    feature_names = vectorizer.get_feature_names_out()
    res_vec = matrix[0].toarray().ravel()
    jd_vec = matrix[1].toarray().ravel()

    # Shared terms ranked by joint TF-IDF weight
    joint = res_vec * jd_vec
    shared_idx = [i for i in joint.argsort()[::-1] if joint[i] > 0][:top_k]
    shared_terms = [str(feature_names[i]) for i in shared_idx]

    # Prominent JD terms absent from resume text
    missed_idx = [i for i in jd_vec.argsort()[::-1] if jd_vec[i] > 0 and res_vec[i] == 0][:top_k]
    missed_terms = [str(feature_names[i]) for i in missed_idx]

    return TfidfComparisonResult(
        document_similarity_pct=round(raw_cos * 100.0, 1),
        raw_cosine=round(raw_cos, 4),
        shared_top_terms=shared_terms,
        missed_jd_terms=missed_terms,
    )
