"""Page 2 — Resume Analyzer: Upload PDF/DOCX/TXT, detect sections, OCR warnings & skills."""

from __future__ import annotations

import streamlit as st

from core.parser import DocumentParseError, parse_resume_bytes, parse_resume_text
from core.skills import extract_skills_from_sections
from data.sample_resumes_jds import SAMPLE_PROFILE_MAP, SAMPLE_PROFILES
from ui.components import render_skill_badges, render_wrapped_quote
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
    render_page_hero,
)

render_page_hero(
    title="Resume Analyzer",
    purpose="Upload your resume so CareerLens can read its sections, check readability, and extract your verified skills.",
    badge_text="Step 1 of 6 — Resume Input",
)

render_demo_notice()

render_instructions_box(
    [
        "Choose File Upload (PDF, DOCX, or TXT) or Paste Resume Text.",
        "Click Analyze to extract sections like Skills, Experience, Projects, and Education.",
        "Review the detected skills below to make sure nothing important was missed due to formatting.",
    ],
    example_tip="If your PDF was scanned as an image, CareerLens will warn you so you can upload a text-based PDF or DOCX.",
)

tab_upload, tab_paste, tab_demo = st.tabs(
    [":material/upload_file: Upload file", ":material/content_paste: Paste text", ":material/science: Try demo resume"]
)

with tab_upload:
    with st.form("resume_upload_form", border=True):
        uploaded = st.file_uploader(
            "Upload your resume (PDF, DOCX, or TXT)",
            type=["pdf", "docx", "txt"],
            help="Processed locally in memory. Raw text is never saved permanently.",
            key="resume_file_uploader",
        )
        submit_file = st.form_submit_button("Analyze Uploaded Resume", type="primary", icon=":material/search:")

    if submit_file:
        if uploaded is None:
            st.warning("Please select a PDF, DOCX, or TXT file first before clicking Analyze.", icon=":material/warning:")
        else:
            try:
                with st.spinner("Reading document structure and sections..."):
                    parsed = parse_resume_bytes(uploaded.getvalue(), uploaded.name)
                st.session_state.resume_data = parsed
                st.session_state.match_result = None
                st.session_state.is_demo_data = False
                st.session_state.demo_profile_label = None
                st.toast("Resume parsed successfully!", icon=":material/check_circle:")
            except DocumentParseError as exc:
                st.error(str(exc), icon=":material/error:")

with tab_paste:
    with st.form("resume_paste_form", border=True):
        pasted_text = st.text_area(
            "Paste your resume text here",
            height=220,
            placeholder="Paste your Summary, Skills, Experience, Projects, and Education...",
            key="resume_paste_area",
        )
        submit_paste = st.form_submit_button("Analyze Pasted Resume", type="primary", icon=":material/search:")

    if submit_paste:
        try:
            with st.spinner("Parsing pasted resume text..."):
                parsed = parse_resume_text(pasted_text, label="pasted_resume.txt")
            st.session_state.resume_data = parsed
            st.session_state.match_result = None
            st.session_state.is_demo_data = False
            st.session_state.demo_profile_label = None
            st.toast("Pasted resume analyzed!", icon=":material/check_circle:")
        except DocumentParseError as exc:
            st.error(str(exc), icon=":material/error:")

with tab_demo:
    with st.container(border=True):
        st.caption("Demonstration resumes are labeled as Demo and never saved permanently.")
        demo_map = {p.label: p.profile_id for p in SAMPLE_PROFILES}
        chosen = st.selectbox("Pick a sample resume", list(demo_map.keys()), key="res_demo_pick")
        if st.button("Load Selected Demo Resume", key="res_demo_btn", type="primary", icon=":material/play_arrow:"):
            prof = SAMPLE_PROFILE_MAP[demo_map[chosen]]
            st.session_state.resume_data = parse_resume_text(prof.resume_text, label=f"{prof.profile_id}_demo.txt")
            st.session_state.match_result = None
            st.session_state.is_demo_data = True
            st.session_state.demo_profile_label = prof.label
            st.rerun()

resume = st.session_state.get("resume_data")
if resume is None:
    with st.container(border=True):
        st.markdown("**:material/upcoming: Waiting for your resume**")
        st.caption("Upload a PDF, DOCX, or TXT file above, paste your text, or try a Demo resume to see extracted sections and skills.")
else:
    if resume.needs_ocr:
        st.error(
            f"**Scanned PDF Detected — OCR Required:** {resume.ocr_reason}",
            icon=":material/document_scanner:",
        )

    with st.container(horizontal=True):
        st.metric("File type", resume.file_type, border=True)
        st.metric("Pages", str(resume.page_count), border=True)
        st.metric("Words extracted", str(resume.word_count), border=True)
        st.metric("Sections detected", str(len(resume.sections)), border=True)
        st.metric("Semantic chunks", str(len(resume.chunks)), border=True)

    extracted_skills = extract_skills_from_sections(resume.sections, resume.raw_text)

    col_left, col_right = st.columns([1.15, 1])
    with col_left:
        with st.container(border=True):
            st.subheader("Detected skills (normalized)", anchor=False)
            st.caption(
                "Short terms like C, R, Go, and AI are context-checked so ordinary English words never cause false matches."
            )
            if not extracted_skills:
                st.warning("No technical skills from the CareerLens taxonomy were detected yet. Check your Skills section wording.")
            else:
                by_cat: dict[str, list[str]] = {}
                for sk in extracted_skills.values():
                    by_cat.setdefault(sk.category, []).append(sk.canonical)
                for cat, names in by_cat.items():
                    st.markdown(f"**{cat}**")
                    render_skill_badges(names, color="blue")

                with st.expander("View exact resume evidence for each skill"):
                    for sk in extracted_skills.values():
                        st.markdown(
                            f"- **{sk.canonical}** (matched `{', '.join(sk.matched_aliases)}` in *{', '.join(sk.sections)}*):"
                        )
                        if sk.evidence_snippets:
                            render_wrapped_quote(sk.evidence_snippets[0])

    with col_right:
        with st.container(border=True):
            st.subheader("Contact & section completeness", anchor=False)
            if resume.contact_summary.detected_items:
                for item in resume.contact_summary.detected_items:
                    st.markdown(f":material/check_circle: {item}")
            else:
                st.caption("No email, phone, LinkedIn, or GitHub link was detected in the top section.")

            st.space("small")
            st.markdown("**Detected sections:**")
            expected = ["summary", "skills", "experience", "projects", "education", "certifications", "achievements"]
            for sec in expected:
                if sec in resume.sections:
                    st.markdown(f":material/check: **{sec.title()}** ({len(resume.sections[sec].split())} words)")
                else:
                    st.markdown(f":material/remove: *{sec.title()}* (not detected)")

    with st.expander("Inspect extracted resume sections"):
        for sec_name, sec_body in resume.sections.items():
            st.markdown(f"**{sec_name.upper()}**")
            render_wrapped_quote(sec_body)

    render_next_step_card(
        heading="Analyze the target job description",
        description="Now that CareerLens understands your resume, add the job post you want to apply for.",
        button_label="Go to Job Analyzer",
        target_page_path="app_pages/03_jd_analyzer.py",
        key="res_next_jd",
    )
