"""Headless Streamlit AppTest integration tests across all 8 CareerLens pages."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")

ALL_PAGES = [
    "app_pages/01_home_dashboard.py",
    "app_pages/02_resume_analyzer.py",
    "app_pages/03_jd_analyzer.py",
    "app_pages/04_resume_job_matching.py",
    "app_pages/05_skill_gap_analysis.py",
    "app_pages/06_resume_improvement.py",
    "app_pages/07_interview_prep.py",
    "app_pages/08_about_careerlens.py",
]


def test_all_eight_pages_render_without_exceptions_empty_state():
    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception

    for page_path in ALL_PAGES:
        at.switch_page(page_path).run()
        assert not at.exception, f"Exception on {page_path}: {at.exception}"


def test_demo_load_workflow_and_privacy_clear():
    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not at.exception

    # Click "Load Demo Resume & Job Post" on Home Dashboard
    at.button(key="home_load_demo").click().run()
    assert not at.exception
    assert at.session_state["resume_data"] is not None
    assert at.session_state["jd_data"] is not None
    assert at.session_state["is_demo_data"] is True

    # Visit Resume Analyzer, JD Analyzer, Skill Gap, Resume Improvement, Interview Prep, About
    for page_path in (
        "app_pages/02_resume_analyzer.py",
        "app_pages/03_jd_analyzer.py",
        "app_pages/05_skill_gap_analysis.py",
        "app_pages/06_resume_improvement.py",
        "app_pages/07_interview_prep.py",
        "app_pages/08_about_careerlens.py",
    ):
        at.switch_page(page_path).run()
        assert not at.exception, f"Exception on {page_path} with demo loaded: {at.exception}"

    # Clear active data via sidebar privacy button
    at.button(key="sidebar_clear_memory").click().run()
    assert not at.exception
    assert at.session_state["resume_data"] is None
    assert at.session_state["jd_data"] is None
    assert at.session_state["match_result"] is None


def test_paste_forms_handle_short_invalid_input_gracefully():
    at = AppTest.from_file(APP_PATH, default_timeout=15).run()
    at.switch_page("app_pages/02_resume_analyzer.py").run()
    at.text_area(key="resume_paste_area").set_value("hi").run()
    at.button[0].click()
    # Submit the paste form via its submit button
    for btn in at.button:
        if "Analyze Pasted Resume" in btn.label:
            btn.click().run()
            break
    assert not at.exception
    assert at.error

    at.switch_page("app_pages/03_jd_analyzer.py").run()
    at.text_area(key="jd_paste_area").set_value("short").run()
    for btn in at.button:
        if "Analyze Job Description" in btn.label:
            btn.click().run()
            break
    assert not at.exception
    assert at.error


def test_end_to_end_sbert_matching_and_pages_five_to_eight():
    at = AppTest.from_file(APP_PATH, default_timeout=45).run()
    assert not at.exception

    # 1. Load Demo Resume & Job Post on Home Dashboard
    at.button(key="home_load_demo").click().run()
    assert not at.exception

    # 2. Switch to Resume-Job Matching and click Run AI Match Analysis
    at.switch_page("app_pages/04_resume_job_matching.py").run()
    assert not at.exception
    at.button(key="run_match_btn").click().run()
    assert not at.exception
    match = at.session_state["match_result"]
    assert match is not None
    assert 0.0 < match.overall_score <= 100.0
    assert match.tfidf_baseline.document_similarity_pct >= 0.0
    assert len(match.requirement_matches) >= 3

    # 3. Test opt-in consent save + privacy database wipe
    at.checkbox(key="save_consent_chk").check().run()
    at.button(key="save_summary_btn").click().run()
    assert not at.exception
    at.button(key="sidebar_wipe_db").click().run()
    assert not at.exception

    # 4. Walk through Skill Gap, Resume Improvement, Interview Prep, and About with match_result active
    for page_path in (
        "app_pages/05_skill_gap_analysis.py",
        "app_pages/06_resume_improvement.py",
        "app_pages/07_interview_prep.py",
        "app_pages/08_about_careerlens.py",
    ):
        at.switch_page(page_path).run()
        assert not at.exception, f"Exception on {page_path} after SBERT match: {at.exception}"

    # Clean up active state
    at.button(key="sidebar_clear_memory").click().run()
    assert not at.exception


def test_branding_assets_exist_and_non_empty():
    branding = Path(__file__).resolve().parent.parent / "assets" / "branding"
    expected = [
        "careerlens_logo.svg",
        "careerlens_icon.svg",
        "careerlens_wordmark.svg",
        "favicon.png",
        "brand_preview.png",
    ]
    for fname in expected:
        p = branding / fname
        assert p.is_file(), f"Missing brand asset: {p}"
        assert p.stat().st_size > 0, f"Empty brand asset: {p}"


