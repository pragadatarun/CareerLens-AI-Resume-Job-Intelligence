"""Page 7 — Interview Preparation: Retrieval-based Technical, HR, and Project-Based prep."""

from __future__ import annotations

import streamlit as st

from core.advisor import generate_interview_prep
from ui.components import try_get_model_safe
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
    render_page_hero,
)

render_page_hero(
    title="Interview Preparation",
    purpose="Practice realistic technical, HR, and project-specific questions tailored to your resume, target role, and skill gaps.",
    badge_text="Step 6 of 6 — Interview Readiness",
)

render_demo_notice()

render_instructions_box(
    [
        "Filter questions by Category (Technical, HR & Behavioral, Project-Based) or Difficulty (Beginner, Intermediate, Advanced).",
        "Practice answering each question aloud first, then open 'View sample answer & beginner tip' to check your structure.",
        "Pay special attention to Project-Based questions—they come directly from lines in your resume!",
    ],
    example_tip="Use STAR (Situation, Task, Action, Result) for HR and project challenge questions.",
)

resume = st.session_state.get("resume_data")
jd = st.session_state.get("jd_data")
match = st.session_state.get("match_result")

if resume is None and jd is None:
    st.info(
        "Tip: Upload a resume or add a job description first for personalized questions. Showing general starter prep below.",
        icon=":material/info:",
    )

# Use cached Sentence-BERT semantic retrieval whenever a job description is active
model = None
if jd is not None:
    model, _ = try_get_model_safe()

questions, retrieval_mode = generate_interview_prep(
    resume=resume,
    jd=jd,
    match_result=match,
    model=model,
)

mode_label = (
    "Sentence-BERT semantic retrieval + skill tags (CPU)"
    if retrieval_mode == "semantic_sbert_and_skills"
    else "Skill-tag & keyword retrieval (curated local bank)"
)

with st.container(horizontal=True):
    st.metric("Questions prepared", str(len(questions)), border=True)
    st.metric("Technical", str(sum(1 for q in questions if q.category == "Technical")), border=True)
    st.metric("HR & Behavioral", str(sum(1 for q in questions if q.category == "HR & Behavioral")), border=True)
    st.metric("Project-Based", str(sum(1 for q in questions if q.category == "Project-Based")), border=True)

st.caption(f"Question selection engine: **{mode_label}** — zero external paid APIs used.")


@st.fragment
def interview_practice_deck() -> None:
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cat_filter = st.segmented_control(
            "Category",
            options=["All", "Technical", "HR & Behavioral", "Project-Based"],
            default="All",
            key="int_cat_filter",
        )
    with col_f2:
        diff_filter = st.segmented_control(
            "Difficulty",
            options=["All", "Beginner", "Intermediate", "Advanced"],
            default="All",
            key="int_diff_filter",
        )

    shown = [
        q
        for q in questions
        if (cat_filter in (None, "All") or q.category == cat_filter)
        and (diff_filter in (None, "All") or q.difficulty == diff_filter)
    ]

    if not shown:
        st.caption("No questions match this filter combination. Try switching to 'All'.")
        return

    for idx, q in enumerate(shown, start=1):
        diff_color = "green" if q.difficulty == "Beginner" else "orange" if q.difficulty == "Intermediate" else "red"
        with st.container(border=True):
            st.markdown(
                f"**:blue-badge[{q.category}] :{diff_color}-badge[{q.difficulty}]** &nbsp; *{q.topic}*"
            )
            st.markdown(f"**Q{idx}. {q.question}**")
            st.caption(f"Why interviewers ask this: {q.why_asked}")
            with st.expander("View sample answer & beginner tip"):
                st.markdown(f"**Sample answer guide:** {q.sample_answer}")
                st.info(f"**Beginner tip:** {q.beginner_tip}", icon=":material/lightbulb:")


interview_practice_deck()

render_next_step_card(
    heading="Explore how CareerLens works under the hood",
    description="View the brand identity, system architecture, Sentence-BERT vs TF-IDF methodology, privacy model, and evaluation metrics.",
    button_label="Open About CareerLens",
    target_page_path="app_pages/08_about_careerlens.py",
    key="int_next_about",
)
