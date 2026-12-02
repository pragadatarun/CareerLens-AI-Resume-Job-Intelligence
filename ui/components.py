"""Shared cached resources and premium CareerLens UI components."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

from core.config import EMBEDDING_MODEL_NAME, LOCAL_MODEL_DIR
from core.embeddings import get_embedding_model
from storage.db import SessionStore

BRANDING_DIR = Path(__file__).resolve().parent.parent / "assets" / "branding"
ICON_SVG_PATH = BRANDING_DIR / "careerlens_icon.svg"
LOGO_SVG_PATH = BRANDING_DIR / "careerlens_logo.svg"
FAVICON_PATH = BRANDING_DIR / "favicon.png"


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
            f"Verify internet connectivity to Hugging Face or local weights in `{LOCAL_MODEL_DIR}`. "
            f"Technical detail: {exc}"
        )
        return None, msg


@st.cache_resource
def get_session_store() -> SessionStore:
    """Return a shared SQLite SessionStore instance."""
    return SessionStore()


@st.cache_data
def load_brand_svg(svg_name: str) -> str:
    """Read an inline SVG asset cleanly from assets/branding."""
    svg_path = BRANDING_DIR / svg_name
    if svg_path.is_file():
        return svg_path.read_text(encoding="utf-8")
    return ""


@st.cache_data
def load_favicon_data_uri() -> str:
    """Return a base64 data URI for favicon.png (safe inside st.html without SVG sanitization)."""
    if FAVICON_PATH.is_file():
        b64 = base64.b64encode(FAVICON_PATH.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    return ""


_COLOR_HEX = {
    "green": ("#10B981", "rgba(16, 185, 129, 0.40)", "rgba(16, 185, 129, 0.14)"),
    "cyan": ("#22D3EE", "rgba(34, 211, 238, 0.40)", "rgba(34, 211, 238, 0.14)"),
    "amber": ("#F59E0B", "rgba(245, 158, 11, 0.40)", "rgba(245, 158, 11, 0.14)"),
    "rose": ("#F43F5E", "rgba(244, 63, 94, 0.40)", "rgba(244, 63, 94, 0.14)"),
    "blue": ("#3B82F6", "rgba(59, 130, 246, 0.40)", "rgba(59, 130, 246, 0.14)"),
    "violet": ("#8B5CF6", "rgba(139, 92, 246, 0.40)", "rgba(139, 92, 246, 0.14)"),
}


def render_brand_hero() -> None:
    """Render the flagship CareerLens hero with crisp brand icon, tagline, and mission."""
    icon_uri = load_favicon_data_uri()
    icon_html = (
        f'<img src="{icon_uri}" width="60" height="60" alt="CareerLens Logo" '
        'style="display:block; border-radius:14px; box-shadow:0 6px 20px rgba(34,211,238,0.22);" />'
        if icon_uri
        else ""
    )
    st.html(
        f"""
        <div class="cl-brand-hero">
            <div class="cl-brand-lockup">
                <div>{icon_html}</div>
                <div>
                    <div class="cl-brand-name">Career<span>Lens</span></div>
                    <div class="cl-brand-tagline">Analyze. Match. Grow.</div>
                </div>
            </div>
            <h1 class="cl-hero-headline">Your AI Career Copilot.</h1>
            <p class="cl-hero-support">Smarter Resumes. Better Matches. Brighter Careers.</p>
            <p class="cl-hero-desc">
                Understand how your resume aligns with real job requirements using explainable Sentence-BERT AI,
                verifiable resume evidence, prioritized skill-gap roadmaps, and personalized interview prep—processed
                privately with zero paid APIs.
            </p>
        </div>
        """
    )


def render_animated_score_card(
    *,
    title: str,
    score_pct: float,
    band_label: str,
    summary: str,
    color_token: str = "cyan",
) -> None:
    """Render a CSS conic-gradient circular gauge + animated progress bar with plain-English text."""
    clamped = max(0.0, min(100.0, score_pct))
    accent, border_rgba, glow_rgba = _COLOR_HEX.get(color_token, _COLOR_HEX["cyan"])

    st.html(
        f"""
        <div class="cl-score-card" style="--cl-accent:{accent}; --cl-accent-border:{border_rgba}; --cl-accent-glow:{glow_rgba};">
            <div style="font-size:0.84rem; color:#94A3B8; font-weight:600; margin-bottom:0.75rem; letter-spacing:0.02em;">
                {html.escape(title)}
            </div>
            <div class="cl-gauge-wrap">
                <div style="width:114px; height:114px; border-radius:50%; padding:9px; flex-shrink:0;
                            background:conic-gradient(from 0deg, #22D3EE 0%, {accent} {clamped:.1f}%, rgba(30,41,59,0.92) {clamped:.1f}% 100%);
                            box-shadow:0 0 22px {glow_rgba};">
                    <div style="width:100%; height:100%; border-radius:50%; background:#0B1020;
                                display:flex; align-items:center; justify-content:center;
                                border:1px solid rgba(248,250,252,0.06);">
                        <span style="font-size:1.45rem; font-weight:700; color:{accent}; letter-spacing:-0.02em;">
                            {clamped:.1f}%
                        </span>
                    </div>
                </div>
                <div style="flex:1; min-width:190px;">
                    <div style="display:inline-block; padding:0.22rem 0.72rem; border-radius:999px; font-size:0.85rem; font-weight:600; color:{accent}; background:rgba(15,23,42,0.88); border:1px solid {border_rgba}; margin-bottom:0.45rem;">
                        {html.escape(band_label)}
                    </div>
                    <p style="margin:0 0 0.55rem 0; color:#E2E8F0; font-size:0.94rem; line-height:1.5;">
                        {html.escape(summary)}
                    </p>
                    <div class="cl-progress-track" style="display:block; width:100%; height:9px; border-radius:999px; background:rgba(30,41,59,0.92); overflow:hidden;">
                        <div class="cl-progress-fill" style="display:block; width:{clamped:.1f}%; height:9px; border-radius:999px; background:linear-gradient(90deg, #3B82F6, {accent});"></div>
                    </div>
                </div>
            </div>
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
    """Render a compact glass card with an animated horizontal progress bar."""
    clamped = max(0.0, min(100.0, pct))
    st.html(
        f"""
        <div style="padding:0.9rem 1.05rem; border-radius:14px; background:linear-gradient(155deg, rgba(16,26,48,0.82), rgba(11,16,32,0.78)); border:1px solid rgba(56,189,248,0.18); margin-bottom:0.55rem;">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">
                <span style="font-weight:600; color:#F8FAFC; font-size:0.94rem;">{html.escape(label)}</span>
                <span style="font-weight:700; color:{color_hex}; font-size:0.96rem;">{clamped:.1f}%</span>
            </div>
            <div class="cl-progress-track">
                <div class="cl-progress-fill" style="width:{clamped:.1f}%; background:linear-gradient(90deg, #3B82F6, {color_hex});"></div>
            </div>
            <div style="margin-top:0.42rem; font-size:0.82rem; color:#94A3B8; line-height:1.4;">{html.escape(caption)}</div>
        </div>
        """
    )


def render_wrapped_quote(text: str) -> None:
    """Render an original resume snippet cleanly with full word wrapping on mobile & desktop."""
    st.html(f'<div class="cl-quote-box">{html.escape(text)}</div>')


def render_skill_badges(skills: list[str], color: str = "blue") -> None:
    """Render a clean inline list of Streamlit colored badges."""
    if not skills:
        st.caption("None detected in this category.")
        return
    badge_line = " ".join(f":{color}-badge[{s}]" for s in skills)
    st.markdown(badge_line)
