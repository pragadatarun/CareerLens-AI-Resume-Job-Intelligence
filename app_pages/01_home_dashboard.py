"""Page 1 — Home Dashboard: CareerLens Brand Hero, Real Session Insights & Guided Workflow."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from core.parser import parse_job_description, parse_resume_text
from core.skills import extract_skills_from_sections
from data.sample_resumes_jds import SAMPLE_PROFILE_MAP, SAMPLE_PROFILES
from ui.components import (
    get_session_store,
    render_animated_score_card,
    render_brand_hero,
    render_progress_bar_card,
)
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
)

render_brand_hero()
render_demo_notice()

has_resume = st.session_state.get("resume_data") is not None
has_jd = st.session_state.get("jd_data") is not None
has_match = st.session_state.get("match_result") is not None

# Primary action CTA bar
with st.container(border=True):
    st.markdown("**:material/rocket_launch: Ready to analyze your career fit?**")
    st.caption("Upload a PDF, DOCX, or TXT resume—processed privately in memory.")
    col_cta2, col_cta3 = st.columns(2)
    with col_cta2:
        if st.button(
            "Begin Resume Analysis",
            key="home_cta_start",
            type="primary",
            width="stretch",
            icon=":material/upload_file:",
        ):
            st.switch_page("app_pages/02_resume_analyzer.py")
    with col_cta3:
        if has_match:
            if st.button(
                "View Match Results",
                key="home_cta_match",
                width="stretch",
                icon=":material/hub:",
            ):
                st.switch_page("app_pages/04_resume_job_matching.py")
        else:
            if st.button(
                "Add Job Description",
                key="home_cta_jd",
                width="stretch",
                icon=":material/work:",
            ):
                st.switch_page("app_pages/03_jd_analyzer.py")

render_instructions_box(
    [
        "Upload your resume (PDF, DOCX, or TXT) on the Resume Analyzer page — or load a Demo Profile below.",
        "Paste a target job description on the Job Description Analyzer page.",
        "Click Run AI Match Analysis on Resume-Job Matching to view your alignment score and resume evidence.",
        "Explore Skill Gap Analysis, Resume Improvement, and Interview Preparation.",
    ],
    example_tip="New to CareerLens? Load one of the Demo Profiles below to explore the full AI pipeline in seconds.",
    expanded=False,
)

# Real active session insights (NEVER fabricated—only shown for genuine loaded/analyzed data)
if has_resume or has_match:
    st.subheader("Active session snapshot", anchor=False)
    if has_match:
        match = st.session_state.match_result
        col_m1, col_m2 = st.columns([1.2, 1])
        with col_m1:
            render_animated_score_card(
                title=f"Latest Alignment — {match.job_title}",
                score_pct=match.overall_score,
                band_label=match.score_band.label,
                summary=match.score_band.summary,
                color_token=match.score_band.color_token,
            )
            st.caption("Measures text & skill alignment—not hiring probability.")
        with col_m2:
            with st.container(border=True):
                st.markdown("**:material/donut_large: Skill coverage breakdown**")
                gap = match.skill_gap
                render_progress_bar_card(
                    label="Verified Skill Coverage",
                    pct=gap.skill_score_pct,
                    caption=f"{len(gap.matched)} matched · {len(gap.partial)} partial · {len(gap.missing)} missing",
                    color_hex="#22D3EE",
                )
                skill_df = pd.DataFrame(
                    [
                        {"Status": "Matched", "Count": len(gap.matched)},
                        {"Status": "Partial", "Count": len(gap.partial)},
                        {"Status": "Missing", "Count": len(gap.missing)},
                    ]
                )
                donut = (
                    alt.Chart(skill_df)
                    .mark_arc(innerRadius=34, outerRadius=56)
                    .encode(
                        theta=alt.Theta("Count:Q"),
                        color=alt.Color(
                            "Status:N",
                            scale=alt.Scale(
                                domain=["Matched", "Partial", "Missing"],
                                range=["#10B981", "#F59E0B", "#F43F5E"],
                            ),
                            legend=alt.Legend(
                                orient="bottom",
                                columns=3,
                                symbolSize=70,
                                labelFontSize=11,
                                labelColor="#E2E8F0",
                                title=None,
                            ),
                        ),
                        tooltip=["Status", "Count"],
                    )
                    .properties(height=165, padding={"left": 4, "right": 4, "top": 4, "bottom": 6})
                    .configure_view(strokeWidth=0)
                    .configure(background="transparent")
                )
                st.altair_chart(donut, width="stretch")
    elif has_resume:
        resume = st.session_state.resume_data
        skills_found = extract_skills_from_sections(resume.sections, resume.raw_text)
        with st.container(border=True):
            st.markdown(f"**:material/description: Loaded Resume Overview — `{resume.filename}`**")
            with st.container(horizontal=True):
                st.metric("Format", resume.file_type, border=True)
                st.metric("Words", str(resume.word_count), border=True)
                st.metric("Sections", str(len(resume.sections)), border=True)
                st.metric("Normalized skills", str(len(skills_found)), border=True)

# Workflow cards for all features
st.subheader("Explore the 6-step AI workflow", anchor=False)
workflow_steps = [
    ("1. Resume Analyzer", "Parse PDF/DOCX/TXT, check OCR & extract verified skills.", has_resume, "app_pages/02_resume_analyzer.py", ":material/description:"),
    ("2. Job Description Analyzer", "Separate must-have vs. nice-to-have skills clearly.", has_jd, "app_pages/03_jd_analyzer.py", ":material/work:"),
    ("3. Resume-Job Matching", "Compare meaning with Sentence-BERT & TF-IDF baseline.", has_match, "app_pages/04_resume_job_matching.py", ":material/hub:"),
    ("4. Skill Gap Analysis", "See matched, partial & missing skills with learning order.", has_match, "app_pages/05_skill_gap_analysis.py", ":material/analytics:"),
    ("5. Resume Improvement", "Upgrade weak action verbs & vague bullets honestly.", has_resume, "app_pages/06_resume_improvement.py", ":material/auto_fix_high:"),
    ("6. Interview Preparation", "Practice Technical, HR & Project questions offline.", has_resume or has_jd, "app_pages/07_interview_prep.py", ":material/forum:"),
]

cols_top = st.columns(3)
cols_bot = st.columns(3)
for idx, (step_title, step_desc, done, page_path, icon_tok) in enumerate(workflow_steps):
    target_col = cols_top[idx] if idx < 3 else cols_bot[idx - 3]
    with target_col:
        with st.container(border=True):
            status_badge = ":green-badge[Ready / Done]" if done else ":blue-badge[Step Ready]"
            st.markdown(f"{icon_tok} **{step_title}**")
            st.markdown(status_badge)
            st.caption(step_desc)
            if st.button(f"Open {step_title.split('. ', 1)[1]}", key=f"home_nav_{idx}", width="stretch"):
                st.switch_page(page_path)

st.space("small")

# Quick-start demo loader
with st.container(border=True):
    st.subheader("Quick start with demonstration profiles", anchor=False)
    st.caption(
        "Try CareerLens instantly using curated student, fresher, and developer sample profiles. "
        "Demo data is clearly labeled and stays separate from your own uploads."
    )
    demo_options = {p.label: p.profile_id for p in SAMPLE_PROFILES}
    selected_label = st.selectbox(
        "Choose a sample student or developer profile",
        options=list(demo_options.keys()),
        key="home_demo_select",
    )
    selected_profile = SAMPLE_PROFILE_MAP[demo_options[selected_label]]
    st.caption(f"**Profile:** {selected_profile.audience} — {selected_profile.description}")

    col_load, col_about = st.columns([2, 1])
    with col_load:
        if st.button(
            "Load Demo Resume & Job Post",
            key="home_load_demo",
            type="primary",
            width="stretch",
            icon=":material/play_arrow:",
        ):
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
        if st.button("About CareerLens", key="home_nav_about", width="stretch", icon=":material/info:"):
            st.switch_page("app_pages/08_about_careerlens.py")

# Explicitly saved recent sessions (shown ONLY if user opted in)
store = get_session_store()
recent = store.list_recent_sessions(limit=5)
if recent:
    with st.container(border=True):
        st.subheader("Saved analysis history", anchor=False)
        st.caption("Showing only minimal numeric summaries you explicitly consented to save (no raw resume text is stored).")
        df = pd.DataFrame(
            [
                {
                    "Saved At": s.created_at,
                    "Target Role": s.job_title,
                    "Overall Match (%)": s.overall_score,
                    "Result": s.match_band,
                    "Matched": s.matched_count,
                    "Missing": s.missing_count,
                }
                for s in recent
            ]
        )
        st.dataframe(df, hide_index=True, width="stretch")

# Privacy-first reassurance card
with st.container(border=True):
    st.markdown("**:material/verified_user: Privacy-first by design**")
    st.caption(
        "Your uploaded resume is processed temporarily in memory and is never permanently stored or sent to paid third-party AI APIs. "
        "You can wipe active session data or any saved summaries at any time from the sidebar."
    )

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
