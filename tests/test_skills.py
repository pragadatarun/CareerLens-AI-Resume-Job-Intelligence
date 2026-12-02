"""Unit tests for skill extraction, alias normalization, ambiguity guards, and skill gaps."""

from __future__ import annotations

from core.skills import (
    build_skill_gap_report,
    extract_jd_skills,
    extract_skills_from_sections,
)


def test_alias_normalization_and_evidence():
    sections = {
        "skills": "ML, NLP, sklearn, ReactJS, Postgres, GitHub Actions",
        "projects": "Trained a deep learning model using torch and built RESTful APIs.",
    }
    raw = "\n".join(sections.values())
    skills = extract_skills_from_sections(sections, raw)

    assert "Machine Learning" in skills
    assert "Natural Language Processing" in skills
    assert "Scikit-learn" in skills
    assert "React" in skills
    assert "PostgreSQL" in skills
    assert "CI/CD" in skills
    assert "PyTorch" in skills
    assert "REST APIs" in skills
    assert any("sklearn" in a for a in skills["Scikit-learn"].matched_aliases)


def test_short_ambiguous_terms_do_not_false_positive():
    # Words like "go", "car", "are", "main", "aid" must NOT trigger Go, C, R, AI
    sections = {
        "summary": (
            "I am eager to go further in my career, collaborate with teams, "
            "and aid business operations with strong communication."
        ),
        "experience": "Coordinated weekly logistics reports and maintained clear records.",
    }
    raw = "\n".join(sections.values())
    skills = extract_skills_from_sections(sections, raw)

    for forbidden in ("Go", "C", "R", "Artificial Intelligence"):
        assert forbidden not in skills


def test_short_ambiguous_terms_match_in_valid_context():
    sections = {
        "skills": "Programming Languages: C, C++, R, Go, Python",
        "projects": "Built an AI assistant and statistical analysis scripts in RStudio.",
    }
    raw = "\n".join(sections.values())
    skills = extract_skills_from_sections(sections, raw)

    assert "C" in skills
    assert "C++" in skills
    assert "R" in skills
    assert "Go" in skills
    assert "Python" in skills
    assert "Artificial Intelligence" in skills


def test_skill_gap_classification_and_priority():
    res_sections = {"skills": "Python, Docker, SQL", "projects": "Built REST APIs with FastAPI."}
    res_skills = extract_skills_from_sections(res_sections, "\n".join(res_sections.values()))

    jd_skills, jd_imp = extract_jd_skills(
        mandatory_lines=["Python, FastAPI, Kubernetes, PostgreSQL"],
        preferred_lines=["AWS"],
        responsibility_lines=[],
        raw_jd_text="Python, FastAPI, Kubernetes, PostgreSQL, AWS",
    )

    report = build_skill_gap_report(res_skills, jd_skills, jd_imp)
    matched_names = {s.canonical for s in report.matched}
    partial_names = {s.canonical for s in report.partial}
    missing_names = {s.canonical for s in report.missing}

    assert "Python" in matched_names
    assert "FastAPI" in matched_names
    # Docker present -> Kubernetes partial; SQL present -> PostgreSQL partial
    assert "Kubernetes" in partial_names
    assert "PostgreSQL" in partial_names
    assert "AWS" in missing_names
    assert 0.0 < report.skill_score_pct < 100.0
