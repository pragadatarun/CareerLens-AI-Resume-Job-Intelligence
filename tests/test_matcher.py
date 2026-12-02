"""Integration tests for Sentence-BERT embeddings, TF-IDF baseline, matcher, and SQLite store."""

from __future__ import annotations

from pathlib import Path

from core.baseline import compute_tfidf_baseline
from core.embeddings import clear_embedding_cache, encode_texts, get_embedding_model
from core.matcher import run_match_analysis
from core.parser import parse_job_description, parse_resume_text
from storage.db import SessionStore


def test_sbert_model_loads_on_cpu_and_caches_embeddings():
    clear_embedding_cache()
    model = get_embedding_model()
    vecs1, hits1, misses1 = encode_texts(
        ["Built backend REST APIs with Python and FastAPI.", "Trained NLP classifiers in PyTorch."],
        model=model,
    )
    assert vecs1.shape == (2, 384)
    assert hits1 == 0
    assert misses1 == 2

    # Second call with identical text must hit content-hash cache
    vecs2, hits2, misses2 = encode_texts(
        ["Built backend REST APIs with Python and FastAPI."],
        model=model,
    )
    assert hits2 == 1
    assert misses2 == 0
    assert abs(float(vecs1[0] @ vecs2[0]) - 1.0) < 1e-4


def test_matching_ranks_relevant_resume_above_unrelated_resume():
    jd = parse_job_description(
        "Role: Machine Learning Intern\n"
        "Required Skills:\n"
        "- Python, PyTorch, Natural Language Processing, and Scikit-learn\n"
        "- Build semantic text similarity and classification pipelines\n"
        "Preferred:\n"
        "- Experience with Streamlit dashboards and Docker\n"
    )

    strong_resume = parse_resume_text(
        "Summary\nAI/ML student building NLP pipelines.\n"
        "Skills\nPython, PyTorch, Natural Language Processing, Scikit-learn, Sentence Transformers, Streamlit, Docker\n"
        "Projects\n- Built a semantic text similarity search tool using PyTorch and Sentence-BERT.\n"
        "- Evaluated classification models using Scikit-learn.\n"
    )

    unrelated_resume = parse_resume_text(
        "Summary\nRetail store manager with 4 years of inventory and merchandising experience.\n"
        "Skills\nPoint of Sale, Store Operations, Staff Scheduling, Customer Service\n"
        "Experience\n- Managed daily cash register reconciliation and vendor deliveries.\n"
    )

    model = get_embedding_model()
    strong_res = run_match_analysis(strong_resume, jd, model=model)
    weak_res = run_match_analysis(unrelated_resume, jd, model=model)

    assert strong_res.overall_score > weak_res.overall_score
    assert strong_res.semantic_score > weak_res.semantic_score
    assert strong_res.skill_score > weak_res.skill_score
    assert len(strong_res.strong_matches) >= 1
    assert all(m.evidence_snippet for m in strong_res.requirement_matches)
    assert "total_ms" in strong_res.timings_ms


def test_tfidf_baseline_captures_exact_vs_missing_terms():
    res = compute_tfidf_baseline(
        "Developed Python REST APIs using FastAPI and PostgreSQL.",
        "Looking for Python FastAPI developer with Kubernetes experience.",
    )
    assert res.raw_cosine > 0.0
    assert "python" in res.shared_top_terms or "fastapi" in res.shared_top_terms
    assert "kubernetes" in res.missed_jd_terms


def test_session_store_requires_explicit_consent_and_clears(tmp_path: Path):
    db_file = tmp_path / "test_sessions.db"
    store = SessionStore(db_path=db_file)

    # Without consent -> must NOT save
    unconsented_id = store.save_session_summary(
        job_title="Python Developer",
        overall_score=72.0,
        semantic_score=74.0,
        skill_score=70.0,
        tfidf_score=38.0,
        match_band="Good Match",
        matched_count=5,
        partial_count=1,
        missing_count=2,
        top_missing_skills=["Docker", "AWS"],
        total_ms=145.0,
        user_consented=False,
    )
    assert unconsented_id is None
    assert store.list_recent_sessions() == []

    # With consent -> saves minimal summary without raw resume text
    saved_id = store.save_session_summary(
        job_title="Python Developer",
        overall_score=72.0,
        semantic_score=74.0,
        skill_score=70.0,
        tfidf_score=38.0,
        match_band="Good Match",
        matched_count=5,
        partial_count=1,
        missing_count=2,
        top_missing_skills=["Docker", "AWS"],
        total_ms=145.0,
        user_consented=True,
    )
    assert saved_id is not None
    sessions = store.list_recent_sessions()
    assert len(sessions) == 1
    assert sessions[0].job_title == "Python Developer"

    deleted = store.clear_all_sessions()
    assert deleted == 1
    assert store.list_recent_sessions() == []
