"""Consistent beginner-friendly page headers, sidebar branding, instructions, and next steps."""

from __future__ import annotations

import html

import streamlit as st

from core.embeddings import clear_embedding_cache
from ui.components import get_session_store, is_local_model_ready, load_favicon_data_uri


def render_page_hero(
    *,
    title: str,
    purpose: str,
    badge_text: str = "CareerLens AI Workspace",
) -> None:
    """Render a clean glassmorphic header banner explaining the page's purpose."""
    st.html(
        f"""
        <div class="cl-hero">
            <div class="cl-hero-badge">{html.escape(badge_text)}</div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(purpose)}</p>
        </div>
        """
    )


def render_instructions_box(
    steps: list[str],
    *,
    example_tip: str = "",
    expanded: bool = False,
) -> None:
    """Display simple, numbered step-by-step instructions for beginners."""
    with st.expander("How to use this page (Step-by-step guide)", expanded=expanded):
        for i, step in enumerate(steps, start=1):
            st.markdown(f"**Step {i}.** {step}")
        if example_tip:
            st.caption(f"Tip: {example_tip}")


def render_demo_notice() -> None:
    """Clearly mark demonstration data so beginners never confuse it with their own upload."""
    if st.session_state.get("is_demo_data"):
        label = st.session_state.get("demo_profile_label", "Sample Profile")
        st.info(
            f"**Demonstration Mode Active ({label}):** You are viewing built-in sample data so you can "
            "explore how CareerLens works. Upload your own resume or paste your own job post at any time to replace it.",
            icon=":material/science:",
        )


def render_next_step_card(
    *,
    heading: str,
    description: str,
    button_label: str,
    target_page_path: str,
    key: str,
) -> None:
    """Give the user an unambiguous next action to continue the workflow."""
    with st.container(border=True):
        col_text, col_btn = st.columns([2.1, 1.2], vertical_alignment="center")
        with col_text:
            st.markdown(f"**Next step: {heading}**")
            st.caption(description)
        with col_btn:
            if st.button(button_label, key=key, type="primary", width="stretch", icon=":material/arrow_forward:"):
                st.switch_page(target_page_path)


def clear_active_user_data() -> None:
    """Wipe all in-memory resume, JD, match results, and vector cache."""
    for k in ("resume_data", "jd_data", "match_result", "is_demo_data", "demo_profile_label"):
        st.session_state[k] = None
    clear_embedding_cache()


def render_sidebar_panel() -> None:
    """Render unified CareerLens branding, workflow progress, model status, and privacy controls."""
    with st.sidebar:
        icon_uri = load_favicon_data_uri()
        icon_img = (
            f'<img src="{icon_uri}" width="38" height="38" alt="CareerLens" style="display:block; border-radius:9px;" />'
            if icon_uri
            else ""
        )
        st.html(
            f"""
            <div style="display:flex; align-items:center; gap:0.65rem; padding:0.45rem 0.6rem; border-radius:12px; background:rgba(16,26,48,0.85); border:1px solid rgba(34,211,238,0.22); margin-bottom:0.65rem;">
                <div>{icon_img}</div>
                <div>
                    <div style="font-size:1.05rem; font-weight:700; color:#F8FAFC; line-height:1.1;">
                        Career<span style="color:#22D3EE;">Lens</span>
                    </div>
                    <div style="font-size:0.68rem; font-weight:600; letter-spacing:0.14em; text-transform:uppercase; color:#94A3B8; margin-top:2px;">
                        Analyze · Match · Grow
                    </div>
                </div>
            </div>
            """
        )

        st.markdown("**:material/checklist: Workflow progress**")
        has_resume = st.session_state.get("resume_data") is not None
        has_jd = st.session_state.get("jd_data") is not None
        has_match = st.session_state.get("match_result") is not None

        def _status_line(done: bool, label: str) -> str:
            icon = ":material/check_circle:" if done else ":material/radio_button_unchecked:"
            return f"{icon} {label}"

        st.markdown(_status_line(has_resume, "1. Resume added"))
        st.markdown(_status_line(has_jd, "2. Job description added"))
        st.markdown(_status_line(has_match, "3. AI match analyzed"))

        if st.session_state.get("is_demo_data"):
            st.badge("Demo data active", icon=":material/science:", color="orange")

        st.space("small")
        st.markdown("**:material/memory: AI engine**")
        if is_local_model_ready():
            st.caption(":material/bolt: `all-MiniLM-L6-v2` ready (local CPU)")
        else:
            st.caption(":material/cloud_download: `all-MiniLM-L6-v2` cached on CPU at runtime")

        st.space("small")
        st.markdown("**:material/shield_lock: Privacy controls**")
        st.caption(
            "Resumes stay in temporary memory. Raw text and contact details are never saved to disk."
        )

        if st.button("Clear active resume & results", key="sidebar_clear_memory", width="stretch", icon=":material/delete_sweep:"):
            clear_active_user_data()
            st.toast("Active resume and analysis results cleared from memory.", icon=":material/check:")
            st.rerun()

        store = get_session_store()
        saved_count = len(store.list_recent_sessions(limit=50))
        if saved_count > 0:
            if st.button(
                f"Delete {saved_count} saved summary(ies)",
                key="sidebar_wipe_db",
                width="stretch",
                icon=":material/delete_forever:",
            ):
                store.clear_all_sessions()
                st.toast("All saved session summaries deleted from local SQLite.", icon=":material/check:")
                st.rerun()
