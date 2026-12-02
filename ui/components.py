"""Shared cached resources and premium CareerLens UI components."""

from __future__ import annotations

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


_COLOR_HEX = {
    "green": ("#10B981", "rgba(16, 185, 129, 0.40)", "rgba(16, 185, 129, 0.14)"),
    "cyan": ("#22D3EE", "rgba(34, 211, 238, 0.40)", "rgba(34, 211, 238, 0.14)"),
    "amber": ("#F59E0B", "rgba(245, 158, 11, 0.40)", "rgba(245, 158, 11, 0.14)"),
    "rose": ("#F43F5E", "rgba(244, 63, 94, 0.40)", "rgba(244, 63, 94, 0.14)"),
    "blue": ("#3B82F6", "rgba(59, 130, 246, 0.40)", "rgba(59, 130, 246, 0.14)"),
    "violet": ("#8B5CF6", "rgba(139, 92, 246, 0.40)", "rgba(139, 92, 246, 0.14)"),
}


def render_brand_hero() -> None:
    """Render the flagship CareerLens hero with SVG brand mark, tagline, and mission."""
    icon_svg = load_brand_svg("careerlens_icon.svg")
    # Scale inline SVG neatly to 58px for the hero lockup
    icon_inline = icon_svg.replace('width="128" height="128"', 'width="58" height="58"')
    st.html(
        f"""
        <div class="cl-brand-hero">
            <div class="cl-brand-lockup">
                <div>{icon_inline}</div>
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
    """Render an animated SVG circular gauge + score counter with plain-English explanation."""
    clamped = max(0.0, min(100.0, score_pct))
    target_int = round(clamped)
    accent, border_rgba, glow_rgba = _COLOR_HEX.get(color_token, _COLOR_HEX["cyan"])

    radius = 48.0
    circumference = 2.0 * 3.14159265 * radius
    offset = circumference * (1.0 - clamped / 100.0)

    st.html(
        f"""
        <div class="cl-score-card" style="--cl-target:{target_int}; --cl-accent:{accent}; --cl-accent-border:{border_rgba}; --cl-accent-glow:{glow_rgba}; --cl-circ:{circumference:.2f}; --cl-offset:{offset:.2f};">
            <div style="font-size:0.84rem; color:#94A3B8; font-weight:600; margin-bottom:0.65rem; letter-spacing:0.02em;">
                {html.escape(title)}
            </div>
            <div class="cl-gauge-wrap">
                <div class="cl-gauge-svg-box">
                    <svg viewBox="0 0 116 116" width="116" height="116" aria-hidden="true">
                        <defs>
                            <linearGradient id="cl-ring-grad-{target_int}" x1="0%" y1="0%" x2="100%" y2="100%">
                                <stop offset="0%" stop-color="#22D3EE"/>
                                <stop offset="55%" stop-color="{accent}"/>
                                <stop offset="100%" stop-color="#8B5CF6"/>
                            </linearGradient>
                        </defs>
                        <circle cx="58" cy="58" r="48" fill="none" stroke="rgba(30,41,59,0.9)" stroke-width="10"/>
                        <circle class="cl-gauge-ring-fg" cx="58" cy="58" r="48" fill="none"
                                stroke="url(#cl-ring-grad-{target_int})" stroke-width="10"
                                stroke-linecap="round" transform="rotate(-90 58 58)"/>
                    </svg>
                    <div class="cl-score-number" aria-label="{clamped:.1f}%"></div>
                </div>
                <div style="flex:1; min-width:190px;">
                    <div style="display:inline-block; padding:0.22rem 0.7rem; border-radius:999px; font-size:0.85rem; font-weight:600; color:{accent}; background:rgba(15,23,42,0.85); border:1px solid {border_rgba}; margin-bottom:0.45rem;">
                        {html.escape(band_label)}
                    </div>
                    <p style="margin:0; color:#E2E8F0; font-size:0.94rem; line-height:1.5;">
                        {html.escape(summary)}
                    </p>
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
