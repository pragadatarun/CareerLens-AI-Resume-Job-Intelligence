"""Page 6 — Resume Improvement Assistant: Grounded, user-reviewed wording & impact suggestions."""

from __future__ import annotations

import streamlit as st

from core.advisor import analyze_resume_improvements
from ui.components import render_progress_bar_card, render_wrapped_quote
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
    render_page_hero,
)

render_page_hero(
    title="Resume Improvement Assistant",
    purpose="Spot weak action verbs, vague bullets, repeated phrasing, and missing measurable outcomes using your real resume text.",
    badge_text="Step 5 of 6 — Grounded Editing",
)

render_demo_notice()

render_instructions_box(
    [
        "Review each suggestion alongside the exact original line from your resume.",
        "CareerLens never invents numbers, skills, or projects—fill in placeholders like [add your real outcome] using facts from your work.",
        "Tick the review checkbox on suggestions you plan to apply so you can track your edits cleanly.",
    ],
    example_tip="Strong bullets usually follow: Action Verb + What You Built + Tools Used + Real Outcome.",
)

resume = st.session_state.get("resume_data")
match = st.session_state.get("match_result")

if resume is None:
    with st.container(border=True):
        st.warning("Please upload or paste a resume on the Resume Analyzer page first.", icon=":material/warning:")
        if st.button("Open Resume Analyzer", type="primary", icon=":material/upload_file:"):
            st.switch_page("app_pages/02_resume_analyzer.py")
    st.stop()

suggestions = analyze_resume_improvements(resume, match_result=match)

if not suggestions:
    st.success(
        "Your resume bullets already use specific action verbs, clear structure, and measurable details!",
        icon=":material/check_circle:",
    )
else:
    @st.fragment
    def suggestion_review_list() -> None:
        categories = ["All", *sorted({s.category for s in suggestions})]
        selected_cat = st.segmented_control(
            "Filter by suggestion type",
            options=categories,
            default="All",
            key="imp_cat_filter",
        )
        filtered = suggestions if selected_cat in (None, "All") else [s for s in suggestions if s.category == selected_cat]

        accepted = st.session_state.setdefault("accepted_suggestions", {})
        reviewed_count = sum(1 for s in suggestions if accepted.get(s.suggestion_id, False))
        pct_reviewed = (reviewed_count / len(suggestions)) * 100.0 if suggestions else 0.0

        render_progress_bar_card(
            label=f"Suggestion Review Progress ({reviewed_count} / {len(suggestions)} approved)",
            pct=pct_reviewed,
            caption=f"Grounded in `{resume.filename}`. Verify every edit reflects your real experience before applying.",
            color_hex="#10B981",
        )

        for item in filtered:
            with st.container(border=True):
                st.markdown(f":blue-badge[{item.category}] :violet-badge[Section: {item.section.title()}]")
                col_orig, col_new = st.columns(2)
                with col_orig:
                    st.markdown("**Original from your resume**")
                    render_wrapped_quote(item.original_text)
                with col_new:
                    st.markdown("**Suggested improvement**")
                    st.info(item.suggested_improvement, icon=":material/auto_fix_high:")

                st.caption(f"**Why this helps:** {item.reason}")
                checked = st.checkbox(
                    "I have reviewed this suggestion and verified it accurately reflects my real work.",
                    value=accepted.get(item.suggestion_id, False),
                    key=f"chk_{item.suggestion_id}",
                )
                accepted[item.suggestion_id] = checked

    suggestion_review_list()

render_next_step_card(
    heading="Prepare for your interview",
    description="Practice Technical, HR, and Project-Based questions tailored to this role and your actual projects.",
    button_label="Go to Interview Prep",
    target_page_path="app_pages/07_interview_prep.py",
    key="imp_next_interview",
)
