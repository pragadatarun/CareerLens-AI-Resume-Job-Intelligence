"""Shared cached resources and beginner-friendly UI building blocks."""

from __future__ import annotations

import html

import streamlit as st

from core.config import EMBEDDING_MODEL_NAME, LOCAL_MODEL_DIR
from core.embeddings import get_embedding_model
from storage.db import SessionStore


@st.cache_resource(show_spinner="Loading Sentence-BERT AI model on CPU (first launch only)...")
def get_cached_model():
    """Load all-MiniLM-L6-v2 once per Streamlit server process on CPU."""
    return get_embedding_model()


def is_local_model_ready() -> bool:
    """Return True if local model weights exist in models/all-MiniLM-L6-v2."""
    return (LOCAL_MODEL_DIR / "model.safetensors").is_file()


def try_get_model_safe():
    """Return the cached Sentence-BERT model, or (None, friendly_error) if unavailable."""
    try:
        return get_cached_model(), None
    except Exception as exc:
        msg = (
            f"The semantic AI model ({EMBEDDING_MODEL_NAME}) could not be loaded right now. "
            f"Verify that model files exist in `{LOCAL_MODEL_DIR}` or check HTTPS connectivity to Hugging Face. "
            f"Technical detail: {exc}"
        )
        return None, msg


@st.cache_resource
def get_session_store() -> SessionStore:
    """Return a shared SQLite SessionStore instance."""
    return SessionStore()


_COLOR_HEX = {
    "green": ("#10B981", "rgba(16, 185, 129, 0.38)", "rgba(16, 185, 129, 0.14)"),
    "cyan": ("#22D3EE", "rgba(34, 211, 238, 0.38)", "rgba(34, 211, 238, 0.14)"),
    "amber": ("#F59E0B", "rgba(245, 158, 11, 0.38)", "rgba(245, 158, 11, 0.14)"),
    "rose": ("#F43F5E", "rgba(244, 63, 94, 0.38)", "rgba(244, 63, 94, 0.14)"),
    "blue": ("#3B82F6", "rgba(59, 130, 246, 0.38)", "rgba(59, 130, 246, 0.14)"),
    "violet": ("#8B5CF6", "rgba(139, 92, 246, 0.38)", "rgba(139, 92, 246, 0.14)"),
}


def render_animated_score_card(
    *,
    title: str,
    score_pct: float,
    band_label: str,
    summary: str,
    color_token: str = "cyan",
) -> None:
    """Render an animated score counter card with plain-English explanation."""
    target_int = max(0, min(100, round(score_pct)))
    accent, border_rgba, glow_rgba = _COLOR_HEX.get(color_token, _COLOR_HEX["cyan"])
    st.html(
        f"""
        <div class="cl-score-card" style="--cl-target:{target_int}; --cl-accent:{accent}; --cl-accent-border:{border_rgba}; --cl-accent-glow:{glow_rgba};">
            <div style="font-size:0.85rem; color:#94A3B8; font-weight:600; margin-bottom:0.25rem;">
                {html.escape(title)}
            </div>
            <div style="display:flex; align-items:baseline; gap:0.75rem; flex-wrap:wrap;">
                <div class="cl-score-number" aria-label="{score_pct:.1f}%"></div>
                <span style="font-size:1.05rem; font-weight:600; color:{accent};">
                    {html.escape(band_label)}
                </span>
            </div>
            <div class="cl-progress-track">
                <div class="cl-progress-fill" style="width:{score_pct:.1f}%; background:linear-gradient(90deg, #3B82F6, {accent});"></div>
            </div>
            <p style="margin:0.65rem 0 0 0; color:#CBD5E1; font-size:0.94rem; line-height:1.45;">
                {html.escape(summary)}
            </p>
        </div>
        """
    )


def render_progress_bar_card(
    *,
    label: str,
    pct: float,
    caption: str,
    color_hex: str = "#22D3EE",
) -> None:
    """Render a compact card with an animated horizontal progress bar."""
    clamped = max(0.0, min(100.0, pct))
    st.html(
        f"""
        <div style="padding:0.85rem 1rem; border-radius:12px; background:rgba(13,20,38,0.72); border:1px solid rgba(34,211,238,0.16); margin-bottom:0.5rem;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-weight:600; color:#F1F5F9; font-size:0.95rem;">{html.escape(label)}</span>
                <span style="font-weight:700; color:{color_hex}; font-size:0.95rem;">{clamped:.1f}%</span>
            </div>
            <div class="cl-progress-track">
                <div class="cl-progress-fill" style="width:{clamped:.1f}%; background:{color_hex};"></div>
            </div>
            <div style="margin-top:0.4rem; font-size:0.82rem; color:#94A3B8;">{html.escape(caption)}</div>
        </div>
        """
    )


def render_skill_badges(skills: list[str], color: str = "blue") -> None:
    """Render a clean inline list of Streamlit colored badges."""
    if not skills:
        st.caption("None detected in this category.")
        return
    badge_line = " ".join(f":{color}-badge[{s}]" for s in skills)
    st.markdown(badge_line)
