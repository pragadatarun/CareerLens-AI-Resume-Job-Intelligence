"""Page 5 — Skill Gap Analysis: Matched, partial, missing skills and prioritized learning order."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from core.skills import build_skill_gap_report, extract_jd_skills, extract_skills_from_sections
from ui.components import render_progress_bar_card, render_skill_badges, render_wrapped_quote
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
    render_page_hero,
)

render_page_hero(
    title="Skill Gap Analysis",
    purpose="Compare your verified skills against the job requirements and see the smartest order to close any gaps.",
    badge_text="Step 4 of 6 — Skill Roadmap",
)

render_demo_notice()

render_instructions_box(
    [
        "Review Matched skills (confirmed directly in your resume), Partial skills (related tools or context), and Missing skills.",
        "Focus on Required missing skills first before spending time on Preferred bonus skills.",
        "Follow the Practical Learning Roadmap below to close high-priority gaps.",
    ],
    example_tip="Aliases like 'ML', 'sklearn', and 'Postgres' are automatically normalized to their standard skill names.",
)

resume = st.session_state.get("resume_data")
jd = st.session_state.get("jd_data")
match = st.session_state.get("match_result")

if resume is None or jd is None:
    with st.container(border=True):
        st.warning("Please load both a resume and a job description first so CareerLens can compare skills.", icon=":material/warning:")
        col1, col2 = st.columns(2)
        with col1:
            if resume is None and st.button("Open Resume Analyzer", type="primary", width="stretch", icon=":material/upload_file:"):
                st.switch_page("app_pages/02_resume_analyzer.py")
        with col2:
            if jd is None and st.button("Open Job Analyzer", type="primary", width="stretch", icon=":material/work:"):
                st.switch_page("app_pages/03_jd_analyzer.py")
    st.stop()

if match is not None:
    gap = match.skill_gap
else:
    res_skills = extract_skills_from_sections(resume.sections, resume.raw_text)
    jd_skills, jd_imp = extract_jd_skills(
        jd.mandatory_requirements,
        jd.preferred_requirements,
        jd.responsibilities,
        jd.raw_text,
    )
    gap = build_skill_gap_report(res_skills, jd_skills, jd_imp)
    st.info(
        "Showing direct skill-taxonomy & sibling analysis. Run **Resume-Job Matching** to also include deep semantic context for partial skills.",
        icon=":material/info:",
    )

col_score, col_chart = st.columns([1, 1.25])
with col_score:
    render_progress_bar_card(
        label="Weighted Skill Coverage",
        pct=gap.skill_score_pct,
        caption="Required skills carry higher weight than preferred skills; partial matches receive half credit.",
        color_hex="#22D3EE",
    )
    with st.container(horizontal=True):
        st.metric("Matched", str(len(gap.matched)), border=True)
        st.metric("Partial", str(len(gap.partial)), border=True)
        st.metric("Missing", str(len(gap.missing)), border=True)

with col_chart:
    with st.container(border=True):
        st.subheader("Skill status distribution", anchor=False)
        df = pd.DataFrame(
            [
                {"Status": "Matched", "Skills": len(gap.matched)},
                {"Status": "Partial", "Skills": len(gap.partial)},
                {"Status": "Missing", "Skills": len(gap.missing)},
            ]
        )
        chart = (
            alt.Chart(df)
            .mark_bar(cornerRadiusEnd=7, width=42)
            .encode(
                x=alt.X("Status:N", sort=None, title=None, axis=alt.Axis(labelColor="#F8FAFC", labelAngle=0)),
                y=alt.Y("Skills:Q", axis=alt.Axis(labelColor="#94A3B8", titleColor="#94A3B8", gridColor="rgba(148,163,184,0.12)")),
                color=alt.Color(
                    "Status:N",
                    legend=None,
                    scale=alt.Scale(
                        domain=["Matched", "Partial", "Missing"],
                        range=["#10B981", "#F59E0B", "#F43F5E"],
                    ),
                ),
                tooltip=["Status", "Skills"],
            )
            .properties(height=195, padding={"left": 6, "right": 12, "top": 6, "bottom": 10})
            .configure_view(strokeWidth=0)
            .configure(background="transparent")
        )
        st.altair_chart(chart, width="stretch")

# Badge summaries
col_m, col_p, col_miss = st.columns(3)
with col_m:
    with st.container(border=True):
        st.markdown("**:material/check_circle: Matched skills**")
        render_skill_badges([s.canonical for s in gap.matched], color="green")
with col_p:
    with st.container(border=True):
        st.markdown("**:material/pending: Partially matched**")
        render_skill_badges([s.canonical for s in gap.partial], color="orange")
with col_miss:
    with st.container(border=True):
        st.markdown("**:material/cancel: Missing skills**")
        render_skill_badges([s.canonical for s in gap.missing], color="red")


@st.fragment
def skill_evidence_and_roadmap() -> None:
    if gap.learning_roadmap:
        with st.container(border=True):
            st.subheader("Practical learning roadmap (Prioritized)", anchor=False)
            st.caption("Ordered by job importance (Required before Preferred), mention frequency, and gap status.")
            for rank, item in enumerate(gap.learning_roadmap, start=1):
                badge = ":red-badge[Missing]" if item.status == "missing" else ":orange-badge[Partial]"
                imp_badge = ":blue-badge[Required]" if item.jd_importance == "required" else ":violet-badge[Preferred]"
                with st.expander(f"Priority {rank}: {item.canonical} — {item.category}", expanded=(rank <= 2)):
                    st.markdown(f"{badge} {imp_badge}")
                    st.write(item.reason)
                    st.markdown(f"**How to learn & demonstrate it:** {item.learning_tip}")
                    if item.jd_evidence:
                        st.caption("Where the job asks for it:")
                        render_wrapped_quote(item.jd_evidence[0])
                    if item.resume_evidence:
                        st.caption("Related evidence in your resume:")
                        render_wrapped_quote(item.resume_evidence[0])
    else:
        st.success("Great coverage! All skills detected in this job description were found in your resume.", icon=":material/verified:")

    if gap.matched:
        with st.expander("Inspect evidence for all Matched skills"):
            for item in gap.matched:
                st.markdown(f"- **{item.canonical}** (*{item.jd_importance}*)")
                if item.resume_evidence:
                    render_wrapped_quote(item.resume_evidence[0])


skill_evidence_and_roadmap()

render_next_step_card(
    heading="Strengthen your resume wording",
    description="Get grounded, truthful suggestions to sharpen weak action verbs and highlight measurable outcomes.",
    button_label="Go to Resume Improvement",
    target_page_path="app_pages/06_resume_improvement.py",
    key="gap_next_improve",
)
