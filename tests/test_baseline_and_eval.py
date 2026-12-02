"""Tests for Resume Improvement Advisor, Interview Prep, Sample Profiles, and Evaluation."""

from __future__ import annotations

import json
from pathlib import Path

from core.advisor import analyze_resume_improvements, generate_interview_prep
from core.parser import parse_job_description, parse_resume_text
from data.sample_resumes_jds import SAMPLE_PROFILES
from evaluation.run_evaluation import BENCHMARK_PATH, run_tfidf_only_sanity


def test_advisor_detects_weak_verbs_and_missing_metrics_without_fabricating():
    resume = parse_resume_text(
        "Professional Summary\nCS student.\n"
        "Projects\n"
        "- Worked on a student feedback website using Python and Flask.\n"
        "- Responsible for testing backend database queries.\n"
        "- Helped with building charts.\n"
    )
    suggestions = analyze_resume_improvements(resume)
    categories = {s.category for s in suggestions}
    assert "Weak Action Verb" in categories
    assert "Missing Impact" in categories
    assert all(s.requires_user_review is True for s in suggestions)
    # Ensure it never fabricates fake percentages like "95%" or "40%"
    for s in suggestions:
        assert "95%" not in s.suggested_improvement
        assert "40%" not in s.suggested_improvement


def test_interview_prep_generates_all_categories_and_project_grounding():
    resume = parse_resume_text(
        "Technical Skills\nPython, SQL, FastAPI\n"
        "Projects\n"
        "- Built a FastAPI inventory service with SQLite and automated pytest checks.\n"
    )
    jd = parse_job_description(
        "Role: Junior Python Developer\n"
        "Required:\n- Python, FastAPI, SQL, Docker\n"
    )
    questions, mode = generate_interview_prep(resume=resume, jd=jd, match_result=None, model=None)
    cats = {q.category for q in questions}
    assert "Technical" in cats
    assert "HR & Behavioral" in cats
    assert "Project-Based" in cats
    assert any("FastAPI inventory service" in q.question for q in questions if q.category == "Project-Based")
    assert mode == "skill_and_keyword"


def test_sample_profiles_parse_cleanly_and_are_labeled_demo():
    assert len(SAMPLE_PROFILES) == 5
    for profile in SAMPLE_PROFILES:
        assert profile.is_demo is True
        assert "Demo" in profile.label
        r = parse_resume_text(profile.resume_text, label=f"{profile.profile_id}.txt")
        j = parse_job_description(profile.jd_text)
        assert r.word_count > 30
        assert len(j.requirements) >= 3


def test_benchmark_dataset_valid_and_tfidf_sanity():
    cases = json.loads(Path(BENCHMARK_PATH).read_text(encoding="utf-8"))
    assert len(cases) == 12
    bands = {c["expected_band"] for c in cases}
    assert bands == {"Strong", "Good", "Partial", "Low"}

    sanity = run_tfidf_only_sanity()
    assert len(sanity) == 12
    strong_mean = sum(x["tfidf_pct"] for x in sanity if x["expected_band"] == "Strong") / 3
    low_mean = sum(x["tfidf_pct"] for x in sanity if x["expected_band"] == "Low") / 3
    assert strong_mean > low_mean


def test_interview_prep_semantic_sbert_retrieval_mode():
    from core.embeddings import get_embedding_model

    model = get_embedding_model()
    resume = parse_resume_text(
        "Technical Skills\nPython, PyTorch, Natural Language Processing\n"
        "Projects\n- Built a semantic text similarity engine using Sentence Transformers.\n"
    )
    jd = parse_job_description(
        "Role: NLP Engineer\nRequired:\n- Deep Learning, PyTorch, Sentence Embeddings, Python\n"
    )
    questions, mode = generate_interview_prep(resume=resume, jd=jd, match_result=None, model=model)
    assert mode == "semantic_sbert_and_skills"
    assert len(questions) >= 6

