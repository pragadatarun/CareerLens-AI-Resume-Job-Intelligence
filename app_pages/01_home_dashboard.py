"""Page 1 — Home Dashboard: Beginner-friendly overview, quick start, workflow, and saved summaries."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.parser import parse_job_description, parse_resume_text
from data.sample_resumes_jds import SAMPLE_PROFILE_MAP, SAMPLE_PROFILES
from ui.components import get_session_store
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
    render_page_hero,
)

render_page_hero(
    title="Welcome to CareerLens",
    purpose=(
        "An AI-powered, easy-to-understand resume and job assistant that shows how well your resume fits "
        "a role, explains every match with real evidence, and guides you step by step."
    ),
    badge_text="AI Resume & Job Intelligence",
)

render_demo_notice()

render_instructions_box(
    [
        "Upload your resume (PDF, DOCX, or TXT) on the Resume Analyzer page — or load a Demo Profile below.",
        "Paste a target job description on the Job Description Analyzer page.",
        "Click Analyze on Resume-Job Matching to see your plain-English match result and supporting evidence.",
        "Check Skill Gap Analysis, improve weak bullet points, and practice tailored interview questions.",
    ],
    example_tip="First time here? Click 'Load a Demo Profile' below to test the entire workflow in 10 seconds.",
    expanded=False,
)

# Workflow progress overview
st.subheader("Your 6-step career workflow", anchor=False)
has_resume = st.session_state.get("resume_data") is not None
has_jd = st.session_state.get("jd_data") is not None
has_match = st.session_state.get("match_result") is not None

workflow_steps = [
    ("1. Upload Resume", "Extract sections & skills", has_resume, "app_pages/02_resume_analyzer.py"),
    ("2. Add Job Post", "Separate required vs preferred", has_jd, "app_pages/03_jd_analyzer.py"),
    ("3. AI Match", "Sentence-BERT + TF-IDF check", has_match, "app_pages/04_resume_job_matching.py"),
    ("4. Skill Gaps", "See matched & missing skills", has_match, "app_pages/05_skill_gap_analysis.py"),
    ("5. Improve Resume", "Strengthen real bullet points", has_resume, "app_pages/06_resume_improvement.py"),
    ("6. Interview Prep", "Practice tailored questions", has_resume or has_jd, "app_pages/07_interview_prep.py"),
]

cols_top = st.columns(3)
cols_bot = st.columns(3)
for idx, (step_title, step_desc, done, page_path) in enumerate(workflow_steps):
    target_col = cols_top[idx] if idx < 3 else cols_bot[idx - 3]
    with target_col:
        with st.container(border=True):
            status_badge = ":green-badge[Ready / Done]" if done else ":blue-badge[Next]"
            st.markdown(f"**{step_title}** {status_badge}")
            st.caption(step_desc)
            if st.button(f"Open {step_title.split('. ', 1)[1]}", key=f"home_nav_{idx}", width="stretch"):
                st.switch_page(page_path)

st.space("small")

# Quick-start demo loader (clearly separated & labeled as Demo)
with st.container(border=True):
    st.subheader("Quick start with demonstration profiles", anchor=False)
    st.caption(
        "These built-in examples let students and beginners explore CareerLens immediately. "
        "They are demonstration data only and never mix with your personal files."
    )
    demo_options = {p.label: p.profile_id for p in SAMPLE_PROFILES}
    selected_label = st.selectbox(
        "Choose a sample student or developer profile",
        options=list(demo_options.keys()),
        key="home_demo_select",
    )
    selected_profile = SAMPLE_PROFILE_MAP[demo_options[selected_label]]
    st.caption(f"**Audience:** {selected_profile.audience} — {selected_profile.description}")

    col_load, col_about = st.columns([2, 1])
    with col_load:
        if st.button("Load Demo Resume & Job Post", key="home_load_demo", type="primary", width="stretch", icon=":material/play_arrow:"):
            st.session_state.resume_data = parse_resume_text(
                selected_profile.resume_text,
                label=f"{selected_profile.profile_id}_demo.txt",
            )
            st.session_state.jd_data = parse_job_description(selected_profile.jd_text)
            st.session_state.match_result = None
            st.session_state.is_demo_data = True
            st.session_state.demo_profile_label = selected_profile.label
            st.toast("Demo resume and job post loaded! Next: open Resume-Job Matching.", icon=":material/check_circle:")
            st.rerun()
    with col_about:
        if st.button("About CareerLens & Architecture", key="home_nav_about", width="stretch", icon=":material/info:"):
            st.switch_page("app_pages/08_about_careerlens.py")

# Explicitly saved recent sessions (privacy-first: only shown if user opted in)
store = get_session_store()
recent = store.list_recent_sessions(limit=5)
if recent:
    with st.container(border=True):
        st.subheader("Saved analysis history", anchor=False)
        st.caption("Showing only minimal summaries you explicitly chose to save (raw resume text is never stored).")
        df = pd.DataFrame(
            [
                {
                    "Saved At": s.created_at,
                    "Target Role": s.job_title,
                    "Overall Match (%)": s.overall_score,
                    "Result": s.match_band,
                    "Matched Skills": s.matched_count,
                    "Missing Skills": s.missing_count,
                }
                for s in recent
            ]
        )
        st.dataframe(df, hide_index=True, width="stretch")

if not has_resume:
    render_next_step_card(
        heading="Upload your resume",
        description="Start by uploading a PDF, DOCX, or TXT resume (or pasting text) to see how CareerLens reads your background.",
        button_label="Go to Resume Analyzer",
        target_page_path="app_pages/02_resume_analyzer.py",
        key="home_next_resume",
    )
elif not has_jd:
    render_next_step_card(
        heading="Add a target job description",
        description="Your resume is loaded! Next, paste or upload the job post you want to compare against.",
        button_label="Go to Job Analyzer",
        target_page_path="app_pages/03_jd_analyzer.py",
        key="home_next_jd",
    )
else:
    render_next_step_card(
        heading="Run your AI resume-job match",
        description="Both your resume and job description are ready. Run the Sentence-BERT semantic comparison now.",
        button_label="Go to Matching",
        target_page_path="app_pages/04_resume_job_matching.py",
        key="home_next_match",
    )
