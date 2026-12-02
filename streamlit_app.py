"""CareerLens — Main Streamlit application entrypoint and multipage router."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

_FAVICON = _PROJECT_ROOT / "assets" / "branding" / "favicon.png"
_LOGO_SVG = _PROJECT_ROOT / "assets" / "branding" / "careerlens_logo.svg"
_ICON_SVG = _PROJECT_ROOT / "assets" / "branding" / "careerlens_icon.svg"

st.set_page_config(
    page_title="CareerLens — Your AI Career Copilot",
    page_icon=str(_FAVICON) if _FAVICON.is_file() else ":material/radar:",
    layout="wide",
    initial_sidebar_state="expanded",
)

if _LOGO_SVG.is_file() and _ICON_SVG.is_file():
    st.logo(str(_LOGO_SVG), icon_image=str(_ICON_SVG), size="large")

from ui.guidance import render_sidebar_panel
from ui.styles import inject_global_styles

# Initialize shared session state in one central place
_DEFAULT_STATE = {
    "resume_data": None,
    "jd_data": None,
    "match_result": None,
    "is_demo_data": False,
    "demo_profile_label": None,
    "accepted_suggestions": {},
}
for _key, _default in _DEFAULT_STATE.items():
    if _key not in st.session_state:
        st.session_state[_key] = _default

inject_global_styles()

# Define the 8 application pages using modern st.navigation + st.Page
pages = {
    "Overview": [
        st.Page("app_pages/01_home_dashboard.py", title="Home Dashboard", icon=":material/home:", default=True),
    ],
    "Analyze Inputs": [
        st.Page("app_pages/02_resume_analyzer.py", title="Resume Analyzer", icon=":material/description:"),
        st.Page("app_pages/03_jd_analyzer.py", title="Job Description Analyzer", icon=":material/work:"),
    ],
    "AI Matching & Gaps": [
        st.Page("app_pages/04_resume_job_matching.py", title="Resume-Job Matching", icon=":material/hub:"),
        st.Page("app_pages/05_skill_gap_analysis.py", title="Skill Gap Analysis", icon=":material/analytics:"),
    ],
    "Action & Prep": [
        st.Page("app_pages/06_resume_improvement.py", title="Resume Improvement", icon=":material/auto_fix_high:"),
        st.Page("app_pages/07_interview_prep.py", title="Interview Preparation", icon=":material/forum:"),
    ],
    "System": [
        st.Page("app_pages/08_about_careerlens.py", title="About CareerLens", icon=":material/info:"),
    ],
}

current_page = st.navigation(pages, position="sidebar")
render_sidebar_panel()
current_page.run()
