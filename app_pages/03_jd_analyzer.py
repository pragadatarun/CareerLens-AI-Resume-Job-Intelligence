"""Page 3 — Job Description Analyzer: Extract required vs preferred skills and role expectations."""

from __future__ import annotations

import streamlit as st

from core.parser import DocumentParseError, parse_job_description, parse_resume_bytes
from core.skills import extract_jd_skills
from data.sample_resumes_jds import SAMPLE_PROFILE_MAP, SAMPLE_PROFILES
from ui.components import render_skill_badges
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
    render_page_hero,
)

render_page_hero(
    title="Job Description Analyzer",
    purpose="Break down a job posting into plain-English mandatory skills, nice-to-have skills, and daily responsibilities.",
    badge_text="Step 2 of 6 — Target Role",
)

render_demo_notice()

render_instructions_box(
    [
        "Paste the job posting text (or upload a saved TXT, DOCX, or PDF job post).",
        "Click Analyze Job Description.",
        "Review Must-Have (Required) versus Nice-to-Have (Preferred) skills so you know what matters most.",
    ],
    example_tip="Include section headings like 'Required Skills' and 'Preferred' when available for sharper separation.",
)

tab_paste, tab_file, tab_demo = st.tabs(
    [":material/content_paste: Paste job description", ":material/upload_file: Upload JD file", ":material/science: Try demo job post"]
)

with tab_paste:
    with st.form("jd_paste_form", border=True):
        existing_jd = st.session_state.get("jd_data")
        default_text = existing_jd.raw_text if existing_jd is not None and not st.session_state.get("is_demo_data") else ""
        jd_input = st.text_area(
            "Paste the target job description",
            value=default_text,
            height=220,
            placeholder="Paste job title, required skills, responsibilities, and preferred qualifications...",
            key="jd_paste_area",
        )
        submit_jd = st.form_submit_button("Analyze Job Description", type="primary", icon=":material/search:")

    if submit_jd:
        try:
            with st.spinner("Extracting job requirements and skills..."):
                parsed_jd = parse_job_description(jd_input)
            st.session_state.jd_data = parsed_jd
            st.session_state.match_result = None
            st.toast("Job description analyzed!", icon=":material/check_circle:")
        except DocumentParseError as exc:
            st.error(str(exc), icon=":material/error:")

with tab_file:
    with st.form("jd_upload_form", border=True):
        jd_file = st.file_uploader("Upload a job description (TXT, DOCX, or PDF)", type=["txt", "docx", "pdf"], key="jd_file_up")
        submit_jd_file = st.form_submit_button("Analyze Uploaded JD", type="primary", icon=":material/search:")

    if submit_jd_file:
        if jd_file is None:
            st.warning("Please select a file before clicking Analyze.", icon=":material/warning:")
        else:
            try:
                with st.spinner("Reading and structuring uploaded job description..."):
                    temp_doc = parse_resume_bytes(jd_file.getvalue(), jd_file.name)
                    parsed_jd = parse_job_description(temp_doc.raw_text)
                st.session_state.jd_data = parsed_jd
                st.session_state.match_result = None
                st.toast("Uploaded job description analyzed!", icon=":material/check_circle:")
            except DocumentParseError as exc:
                st.error(str(exc), icon=":material/error:")

with tab_demo:
    with st.container(border=True):
        demo_map = {p.label: p.profile_id for p in SAMPLE_PROFILES}
        pick = st.selectbox("Pick a sample job description", list(demo_map.keys()), key="jd_demo_pick")
        if st.button("Load Selected Demo Job Post", key="jd_demo_btn", type="primary", icon=":material/play_arrow:"):
            prof = SAMPLE_PROFILE_MAP[demo_map[pick]]
            st.session_state.jd_data = parse_job_description(prof.jd_text)
            st.session_state.match_result = None
            st.session_state.is_demo_data = True
            st.session_state.demo_profile_label = prof.label
            st.rerun()

jd = st.session_state.get("jd_data")
if jd is None:
    with st.container(border=True):
        st.markdown("**:material/work_outline: No job description analyzed yet**")
        st.caption("Paste a job posting, upload a saved JD file, or pick a Demo job above to extract required and preferred skills.")
else:
    jd_skills, jd_imp = extract_jd_skills(
        jd.mandatory_requirements,
        jd.preferred_requirements,
        jd.responsibilities,
        jd.raw_text,
    )
    req_skills = [name for name, imp in jd_imp.items() if imp == "required"]
    pref_skills = [name for name, imp in jd_imp.items() if imp == "preferred"]

    with st.container(horizontal=True):
        st.metric("Target role", jd.job_title[:32], border=True)
        st.metric("Requirements parsed", str(len(jd.requirements)), border=True)
        st.metric("Must-have skills", str(len(req_skills)), border=True)
        st.metric("Nice-to-have skills", str(len(pref_skills)), border=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.subheader("Required (Must-Have) skills", anchor=False)
            st.caption("Employers typically screen for these first.")
            render_skill_badges(req_skills, color="blue")

            st.space("small")
            st.subheader("Preferred (Nice-to-Have) skills", anchor=False)
            st.caption("Bonus skills that strengthen your application.")
            render_skill_badges(pref_skills, color="violet")

    with col2:
        with st.container(border=True):
            st.subheader("Experience & education cues", anchor=False)
            if jd.experience_requirements:
                for line in jd.experience_requirements[:5]:
                    st.markdown(f"- {line}")
            else:
                st.caption("No explicit years-of-experience requirement detected.")

            if jd.qualifications:
                st.markdown("**Qualifications mentioned:**")
                for q in jd.qualifications[:4]:
                    st.markdown(f"- {q}")

    with st.expander("View all structured requirements & responsibilities"):
        if jd.mandatory_requirements:
            st.markdown("**Mandatory / Core Requirements**")
            for item in jd.mandatory_requirements:
                st.markdown(f"- {item}")
        if jd.responsibilities:
            st.markdown("**Day-to-Day Responsibilities**")
            for item in jd.responsibilities:
                st.markdown(f"- {item}")
        if jd.preferred_requirements:
            st.markdown("**Preferred / Bonus Qualifications**")
            for item in jd.preferred_requirements:
                st.markdown(f"- {item}")

    if st.session_state.get("resume_data") is None:
        render_next_step_card(
            heading="Upload your resume",
            description="Your job post is ready, but we still need your resume to compare against it.",
            button_label="Go to Resume Analyzer",
            target_page_path="app_pages/02_resume_analyzer.py",
            key="jd_next_res",
        )
    else:
        render_next_step_card(
            heading="Compare your resume with this job",
            description="Both inputs are ready! Run Sentence-BERT semantic matching and inspect evidence.",
            button_label="Go to Matching",
            target_page_path="app_pages/04_resume_job_matching.py",
            key="jd_next_match",
        )
