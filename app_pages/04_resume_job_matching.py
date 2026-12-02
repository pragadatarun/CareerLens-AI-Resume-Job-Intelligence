"""Page 4 — Resume-Job Matching: Sentence-BERT semantic alignment, TF-IDF baseline & evidence."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from core.matcher import run_match_analysis
from ui.components import (
    get_session_store,
    render_animated_score_card,
    render_progress_bar_card,
    try_get_model_safe,
)
from ui.guidance import (
    render_demo_notice,
    render_instructions_box,
    render_next_step_card,
    render_page_hero,
)

render_page_hero(
    title="Resume-Job Matching",
    purpose=(
        "See how closely your resume matches each job requirement using Sentence-BERT semantic understanding "
        "alongside exact resume evidence."
    ),
    badge_text="Step 3 of 6 — Deep Learning Core",
)

render_demo_notice()

render_instructions_box(
    [
        "Make sure both a resume and a job description are loaded.",
        "Click 'Run AI Match Analysis' to compute semantic embeddings on CPU.",
        "Read the plain-English summary first, then inspect which resume lines support each requirement.",
    ],
    example_tip="Alignment score shows text & skill overlap—it is NOT a hiring probability.",
)

resume = st.session_state.get("resume_data")
jd = st.session_state.get("jd_data")

if resume is None or jd is None:
    missing_items = []
    if resume is None:
        missing_items.append("a resume")
    if jd is None:
        missing_items.append("a job description")
    st.warning(f"Please add {' and '.join(missing_items)} before running the match analysis.", icon=":material/warning:")
    col_a, col_b = st.columns(2)
    with col_a:
        if resume is None and st.button("Upload Resume", type="primary", width="stretch"):
            st.switch_page("app_pages/02_resume_analyzer.py")
    with col_b:
        if jd is None and st.button("Add Job Description", type="primary", width="stretch"):
            st.switch_page("app_pages/03_jd_analyzer.py")
    st.stop()

with st.container(border=True):
    col_info, col_run = st.columns([2.5, 1], vertical_alignment="center")
    with col_info:
        st.markdown(f"**Comparing:** `{resume.filename}` vs **{jd.job_title}**")
        st.caption(
            f"{len(resume.chunks)} resume chunk(s) against {len(jd.requirements)} job requirement(s). "
            "Cached content hashes avoid recomputing unchanged embeddings."
        )
    with col_run:
        run_clicked = st.button("Run AI Match Analysis", key="run_match_btn", type="primary", width="stretch", icon=":material/hub:")

if run_clicked:
    model, model_err = try_get_model_safe()
    if model is None:
        st.error(model_err, icon=":material/error:")
    else:
        with st.status("Running CareerLens NLP & Deep Learning pipeline...", expanded=True) as status:
            st.write("1. Extracting normalized skills and checking ambiguity rules...")
            st.write("2. Encoding resume chunks & job requirements with `all-MiniLM-L6-v2` on CPU...")
            result = run_match_analysis(resume, jd, model=model)
            st.write("3. Computing requirement-level evidence and TF-IDF baseline...")
            st.session_state.match_result = result
            status.update(
                label=f"Analysis complete in {result.timings_ms.get('total_ms', 0):.0f} ms!",
                state="complete",
                expanded=False,
            )

match = st.session_state.get("match_result")
if match is None:
    st.info("Click **Run AI Match Analysis** above to generate your semantic match report.", icon=":material/play_circle:")
    st.stop()

# 1. Top Plain-English Score Card + Sub-scores
col_score, col_subs = st.columns([1.15, 1])
with col_score:
    render_animated_score_card(
        title=f"Overall Resume–Job Alignment ({match.job_title})",
        score_pct=match.overall_score,
        band_label=match.score_band.label,
        summary=f"{match.score_band.summary} {match.score_band.guidance}",
        color_token=match.score_band.color_token,
    )

with col_subs:
    render_progress_bar_card(
        label="Semantic Meaning Match (Sentence-BERT)",
        pct=match.semantic_score,
        caption="Measures how closely your experience aligns in meaning, even with different phrasing.",
        color_hex="#22D3EE",
    )
    render_progress_bar_card(
        label="Verified Skill Coverage",
        pct=match.skill_score,
        caption=f"{len(match.skill_gap.matched)} matched, {len(match.skill_gap.partial)} partial, {len(match.skill_gap.missing)} missing.",
        color_hex="#3B82F6",
    )
    render_progress_bar_card(
        label="Keyword-Only Baseline (TF-IDF)",
        pct=match.tfidf_baseline.document_similarity_pct,
        caption="Classical exact-word overlap shown as a transparent comparison benchmark.",
        color_hex="#8B5CF6",
    )

st.caption(
    "Important: This score measures how well your resume text aligns with the job description. "
    "It is NOT a prediction or probability of getting hired."
)

# 2. SBERT vs TF-IDF Comparison Chart + Requirement Breakdown Chart
col_c1, col_c2 = st.columns(2)
with col_c1:
    with st.container(border=True):
        st.subheader("Deep Learning vs. Keyword Baseline", anchor=False)
        st.caption(
            "Sentence-BERT understands meaning (e.g., 'RESTful web services' ≈ 'backend APIs'), "
            "whereas TF-IDF only counts exact shared words."
        )
        comp_df = pd.DataFrame(
            [
                {"Method": "Sentence-BERT (Semantic)", "Score (%)": match.semantic_score},
                {"Method": "Skill Taxonomy Coverage", "Score (%)": match.skill_score},
                {"Method": "Overall CareerLens", "Score (%)": match.overall_score},
                {"Method": "TF-IDF (Keyword Baseline)", "Score (%)": match.tfidf_baseline.document_similarity_pct},
            ]
        )
        chart = (
            alt.Chart(comp_df)
            .mark_bar(cornerRadiusEnd=6)
            .encode(
                x=alt.X("Score (%):Q", scale=alt.Scale(domain=[0, 100])),
                y=alt.Y("Method:N", sort=None, title=None),
                color=alt.Color(
                    "Method:N",
                    legend=None,
                    scale=alt.Scale(range=["#22D3EE", "#3B82F6", "#10B981", "#8B5CF6"]),
                ),
                tooltip=["Method", "Score (%)"],
            )
            .properties(height=200)
        )
        st.altair_chart(chart, width="stretch")

with col_c2:
    with st.container(border=True):
        st.subheader("Requirement coverage summary", anchor=False)
        st.caption("How your resume aligns across each individual requirement in the job post.")
        req_df = pd.DataFrame(
            [
                {"Status": "Strong Match", "Count": len(match.strong_matches)},
                {"Status": "Partial Match", "Count": len(match.partial_matches)},
                {"Status": "Missing / Weak", "Count": len(match.missing_requirements)},
            ]
        )
        req_chart = (
            alt.Chart(req_df)
            .mark_bar(cornerRadiusEnd=6)
            .encode(
                x=alt.X("Status:N", sort=None, title=None),
                y=alt.Y("Count:Q", title="Requirements"),
                color=alt.Color(
                    "Status:N",
                    legend=None,
                    scale=alt.Scale(
                        domain=["Strong Match", "Partial Match", "Missing / Weak"],
                        range=["#10B981", "#F59E0B", "#F43F5E"],
                    ),
                ),
                tooltip=["Status", "Count"],
            )
            .properties(height=200)
        )
        st.altair_chart(req_chart, width="stretch")


# 3. Fragment-isolated Requirement Evidence Explorer (no full-app rerun on filter click)
@st.fragment
def requirement_evidence_explorer() -> None:
    with st.container(border=True):
        st.subheader("Requirement-by-requirement evidence", anchor=False)
        st.caption("Every match shows the exact snippet from your resume that supported it.")
        filter_choice = st.segmented_control(
            "Filter requirements",
            options=["All", "Strong", "Partial", "Missing"],
            default="All",
            key="req_filter_seg",
        )
        items = match.requirement_matches
        if filter_choice == "Strong":
            items = match.strong_matches
        elif filter_choice == "Partial":
            items = match.partial_matches
        elif filter_choice == "Missing":
            items = match.missing_requirements

        if not items:
            st.caption("No requirements fall into this filter.")
            return

        for req in items:
            badge = (
                ":green-badge[Strong Match]"
                if req.status == "strong"
                else ":orange-badge[Partial Match]"
                if req.status == "partial"
                else ":red-badge[Missing / Weak]"
            )
            imp_label = f"({req.category.title()})"
            with st.container(border=True):
                st.markdown(f"{badge} **{req.requirement_text}** *{imp_label}*")
                st.write(req.plain_explanation)
                st.caption(
                    f"Best matching resume section: **{req.best_resume_section.title()}** — "
                    f"Evidence: \"{req.evidence_snippet}\""
                )


requirement_evidence_explorer()

# 4. Expandable Technical Explanation (Beginner-friendly separation)
with st.expander("How this score was calculated (Technical Details & CPU Timings)"):
    st.markdown(match.scoring_formula_note)
    st.markdown(
        f"- **TF-IDF shared keywords:** {', '.join(match.tfidf_baseline.shared_top_terms) or 'None'}\n"
        f"- **TF-IDF missed JD terms:** {', '.join(match.tfidf_baseline.missed_jd_terms) or 'None'}\n"
        f"- **Embedding cache hits / misses:** {match.cache_hits} hit(s) / {match.cache_misses} computed"
    )
    timing_rows = [{"Stage": k, "Time (ms)": v} for k, v in match.timings_ms.items()]
    st.dataframe(pd.DataFrame(timing_rows), hide_index=True, width="stretch")

# 5. Explicit Opt-In Privacy Save
with st.container(border=True):
    st.subheader("Save summary to local history (Optional)", anchor=False)
    consent = st.checkbox(
        "I consent to saving only this score summary (no raw resume text or contact info will be saved).",
        key="save_consent_chk",
    )
    if st.button("Save Analysis Summary", key="save_summary_btn", disabled=not consent, icon=":material/save:"):
        store = get_session_store()
        store.save_session_summary(
            job_title=match.job_title,
            overall_score=match.overall_score,
            semantic_score=match.semantic_score,
            skill_score=match.skill_score,
            tfidf_score=match.tfidf_baseline.document_similarity_pct,
            match_band=match.score_band.label,
            matched_count=len(match.skill_gap.matched),
            partial_count=len(match.skill_gap.partial),
            missing_count=len(match.skill_gap.missing),
            top_missing_skills=[m.canonical for m in match.skill_gap.missing[:5]],
            total_ms=match.timings_ms.get("total_ms", 0.0),
            user_consented=True,
        )
        st.session_state["just_saved_summary"] = True
        st.rerun()

    if st.session_state.pop("just_saved_summary", False):
        st.success("Minimal summary saved locally (no raw resume text stored).", icon=":material/check_circle:")

render_next_step_card(
    heading="Review your Skill Gap Analysis",
    description="See exactly which skills matched, which are partial, and the best order to learn missing ones.",
    button_label="Go to Skill Gaps",
    target_page_path="app_pages/05_skill_gap_analysis.py",
    key="match_next_gaps",
)
