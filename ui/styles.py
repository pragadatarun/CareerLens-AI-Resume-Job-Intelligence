"""Lightweight CSS glassmorphism, subtle atmospheric smoke, and accessible animations."""

from __future__ import annotations

import streamlit as st

GLOBAL_CSS = """
<style>
/* Subtle atmospheric smoke backdrop behind all content (GPU-composited, pointer-events: none) */
.cl-smoke-backdrop {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    background:
        radial-gradient(60% 45% at 15% 18%, rgba(34, 211, 238, 0.08), transparent 70%),
        radial-gradient(50% 40% at 85% 20%, rgba(139, 92, 246, 0.08), transparent 70%),
        radial-gradient(55% 45% at 50% 85%, rgba(59, 130, 246, 0.07), transparent 70%);
}

.cl-smoke-orb {
    position: absolute;
    border-radius: 50%;
    filter: blur(70px);
    opacity: 0.22;
    will-change: transform, opacity;
}

.cl-orb-1 {
    width: 420px;
    height: 420px;
    top: -110px;
    left: -90px;
    background: radial-gradient(circle, rgba(34, 211, 238, 0.45), transparent 70%);
    animation: clDriftOne 22s ease-in-out infinite alternate;
}

.cl-orb-2 {
    width: 460px;
    height: 460px;
    top: 25%;
    right: -130px;
    background: radial-gradient(circle, rgba(139, 92, 246, 0.42), transparent 70%);
    animation: clDriftTwo 26s ease-in-out infinite alternate;
}

.cl-orb-3 {
    width: 380px;
    height: 380px;
    bottom: -120px;
    left: 35%;
    background: radial-gradient(circle, rgba(59, 130, 246, 0.38), transparent 70%);
    animation: clDriftOne 28s ease-in-out infinite alternate-reverse;
}

@keyframes clDriftOne {
    0%   { transform: translate3d(0px, 0px, 0) scale(1); }
    100% { transform: translate3d(38px, 26px, 0) scale(1.08); }
}

@keyframes clDriftTwo {
    0%   { transform: translate3d(0px, 0px, 0) scale(1); }
    100% { transform: translate3d(-34px, 32px, 0) scale(1.06); }
}

/* Keep main app content crisply above the backdrop */
.stApp > header, .stMain, [data-testid="stSidebar"] {
    position: relative;
    z-index: 1;
}

/* Smooth page/card entrance */
@keyframes clFadeInUp {
    from { opacity: 0; transform: translate3d(0, 8px, 0); }
    to   { opacity: 1; transform: translate3d(0, 0, 0); }
}

.stMainBlockContainer {
    animation: clFadeInUp 0.28s ease-out;
}

/* Glassmorphism styling on bordered containers and metrics */
div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stMetric"] {
    background: rgba(13, 20, 38, 0.76);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(34, 211, 238, 0.16) !important;
    box-shadow: 0 8px 28px rgba(2, 6, 23, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.04);
    transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
    animation: clFadeInUp 0.3s ease-out;
}

div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: rgba(34, 211, 238, 0.32) !important;
}

/* Smooth button hover glow */
div.stButton > button {
    transition: transform 0.16s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

div.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 18px rgba(34, 211, 238, 0.22);
}

/* Sidebar navigation polish */
[data-testid="stSidebarNavLink"] {
    border-radius: 10px;
    transition: background-color 0.18s ease, transform 0.16s ease;
}

[data-testid="stSidebarNavLink"]:hover {
    transform: translateX(2px);
}

/* Custom hero and score counter widgets */
.cl-hero {
    padding: 1.35rem 1.5rem;
    border-radius: 14px;
    background: linear-gradient(135deg, rgba(13, 20, 38, 0.92), rgba(15, 23, 42, 0.78));
    border: 1px solid rgba(34, 211, 238, 0.26);
    box-shadow: 0 10px 32px rgba(2, 6, 23, 0.55), 0 0 28px rgba(59, 130, 246, 0.08);
    margin-bottom: 0.75rem;
    animation: clFadeInUp 0.3s ease-out;
}

.cl-hero-badge {
    display: inline-block;
    font-size: 0.76rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #22D3EE;
    background: rgba(34, 211, 238, 0.12);
    border: 1px solid rgba(34, 211, 238, 0.28);
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    margin-bottom: 0.5rem;
}

.cl-hero h1 {
    margin: 0.1rem 0 0.35rem 0;
    font-size: 1.85rem;
    font-weight: 700;
    color: #F8FAFC;
}

.cl-hero p {
    margin: 0;
    color: #CBD5E1;
    font-size: 1rem;
    line-height: 1.55;
}

/* Animated score counter */
@property --cl-score-num {
    syntax: "<integer>";
    initial-value: 0;
    inherits: false;
}

@keyframes clCountUp {
    from { --cl-score-num: 0; }
    to   { --cl-score-num: var(--cl-target, 0); }
}

.cl-score-card {
    padding: 1.2rem 1.35rem;
    border-radius: 14px;
    background: rgba(13, 20, 38, 0.86);
    border: 1px solid var(--cl-accent-border, rgba(34, 211, 238, 0.35));
    box-shadow: 0 8px 26px rgba(2, 6, 23, 0.5), 0 0 20px var(--cl-accent-glow, rgba(34, 211, 238, 0.12));
    animation: clFadeInUp 0.35s ease-out;
}

.cl-score-number {
    font-size: 2.6rem;
    font-weight: 700;
    line-height: 1.05;
    color: var(--cl-accent, #22D3EE);
    counter-reset: clscore var(--cl-score-num);
    animation: clCountUp 0.85s ease-out forwards;
}

.cl-score-number::after {
    content: counter(clscore) "%";
}

.cl-progress-track {
    width: 100%;
    height: 10px;
    border-radius: 999px;
    background: rgba(30, 41, 59, 0.9);
    overflow: hidden;
    margin-top: 0.45rem;
}

@keyframes clGrowBar {
    from { transform: scaleX(0); }
    to   { transform: scaleX(1); }
}

.cl-progress-fill {
    height: 100%;
    border-radius: 999px;
    transform-origin: left center;
    animation: clGrowBar 0.7s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

/* Respect accessibility reduced-motion preference */
@media (prefers-reduced-motion: reduce) {
    .cl-smoke-orb,
    .stMainBlockContainer,
    div[data-testid="stVerticalBlockBorderWrapper"],
    div[data-testid="stMetric"],
    .cl-hero,
    .cl-score-card,
    .cl-score-number,
    .cl-progress-fill {
        animation: none !important;
        transition: none !important;
    }
    .cl-score-number {
        --cl-score-num: var(--cl-target, 0);
    }
}
</style>
"""

SMOKE_HTML = """
<div class="cl-smoke-backdrop" aria-hidden="true">
    <div class="cl-smoke-orb cl-orb-1"></div>
    <div class="cl-smoke-orb cl-orb-2"></div>
    <div class="cl-smoke-orb cl-orb-3"></div>
</div>
"""


def inject_global_styles() -> None:
    """Inject lightweight glassmorphism CSS and atmospheric background layer."""
    st.html(GLOBAL_CSS + SMOKE_HTML)
