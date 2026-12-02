"""Cinematic dark AI SaaS styling, nebula smoke backdrop, and accessible micro-interactions."""

from __future__ import annotations

import streamlit as st

GLOBAL_CSS = """
<style>
:root {
    --cl-bg-main: #060913;
    --cl-bg-secondary: #0B1020;
    --cl-bg-card: #101A30;
    --cl-cyan: #22D3EE;
    --cl-blue: #3B82F6;
    --cl-violet: #8B5CF6;
    --cl-emerald: #10B981;
    --cl-amber: #F59E0B;
    --cl-rose: #F43F5E;
    --cl-text: #F8FAFC;
    --cl-muted: #94A3B8;
}

/* Atmospheric nebula / smoke layer behind main content (GPU-composited only) */
.cl-smoke-backdrop {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    background:
        radial-gradient(62% 48% at 12% 14%, rgba(34, 211, 238, 0.085), transparent 68%),
        radial-gradient(54% 44% at 88% 18%, rgba(139, 92, 246, 0.095), transparent 68%),
        radial-gradient(56% 48% at 48% 92%, rgba(59, 130, 246, 0.075), transparent 70%);
}

.cl-smoke-orb {
    position: absolute;
    border-radius: 50%;
    filter: blur(78px);
    opacity: 0.24;
    will-change: transform, opacity;
}

.cl-orb-1 {
    width: 440px;
    height: 440px;
    top: -130px;
    left: -100px;
    background: radial-gradient(circle, rgba(34, 211, 238, 0.45), transparent 70%);
    animation: clDriftOne 24s ease-in-out infinite alternate;
}

.cl-orb-2 {
    width: 480px;
    height: 480px;
    top: 22%;
    right: -140px;
    background: radial-gradient(circle, rgba(139, 92, 246, 0.44), transparent 70%);
    animation: clDriftTwo 28s ease-in-out infinite alternate;
}

.cl-orb-3 {
    width: 400px;
    height: 400px;
    bottom: -130px;
    left: 34%;
    background: radial-gradient(circle, rgba(59, 130, 246, 0.40), transparent 70%);
    animation: clDriftOne 30s ease-in-out infinite alternate-reverse;
}

@keyframes clDriftOne {
    0%   { transform: translate3d(0px, 0px, 0) scale(1); }
    100% { transform: translate3d(42px, 28px, 0) scale(1.08); }
}

@keyframes clDriftTwo {
    0%   { transform: translate3d(0px, 0px, 0) scale(1); }
    100% { transform: translate3d(-38px, 34px, 0) scale(1.06); }
}

/* Keep foreground UI crisp above atmospheric backdrop */
.stApp > header, .stMain, [data-testid="stSidebar"] {
    position: relative;
    z-index: 1;
}

/* Smooth page & card entrances */
@keyframes clFadeInUp {
    from { opacity: 0; transform: translate3d(0, 10px, 0); }
    to   { opacity: 1; transform: translate3d(0, 0, 0); }
}

.stMainBlockContainer {
    animation: clFadeInUp 0.28s ease-out;
}

/* Glassmorphism cards with subtle cyan-violet rim */
div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stMetric"] {
    background: linear-gradient(155deg, rgba(16, 26, 48, 0.80), rgba(11, 16, 32, 0.74));
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(56, 189, 248, 0.18) !important;
    box-shadow: 0 10px 30px rgba(2, 6, 23, 0.48), inset 0 1px 0 rgba(248, 250, 252, 0.05);
    transition: border-color 0.22s ease, box-shadow 0.22s ease, transform 0.22s ease;
    animation: clFadeInUp 0.30s ease-out;
}

div[data-testid="stVerticalBlockBorderWrapper"]:hover,
div[data-testid="stMetric"]:hover {
    border-color: rgba(34, 211, 238, 0.36) !important;
    box-shadow: 0 12px 34px rgba(2, 6, 23, 0.56), 0 0 22px rgba(34, 211, 238, 0.10);
}

/* Button hover glow & subtle tactile lift */
div.stButton > button,
div.stFormSubmitButton > button {
    transition: transform 0.18s ease, box-shadow 0.22s ease, border-color 0.22s ease, background-color 0.22s ease;
}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(34, 211, 238, 0.25);
}

div.stButton > button[kind="primary"],
div.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #0284C7, #3B82F6 60%, #7C3AED);
    border: 1px solid rgba(34, 211, 238, 0.45);
    color: #F8FAFC;
    font-weight: 600;
}

div.stButton > button[kind="primary"]:hover,
div.stFormSubmitButton > button[kind="primary"]:hover {
    box-shadow: 0 8px 24px rgba(59, 130, 246, 0.38), 0 0 16px rgba(34, 211, 238, 0.28);
}

/* Sidebar navigation active highlight & hover polish */
[data-testid="stSidebarNavLink"] {
    border-radius: 10px;
    margin: 2px 4px;
    transition: background-color 0.18s ease, transform 0.16s ease, border-color 0.18s ease;
}

[data-testid="stSidebarNavLink"]:hover {
    transform: translateX(3px);
    background: rgba(34, 211, 238, 0.08);
}

[data-testid="stSidebarNavLink"][aria-current="page"] {
    background: linear-gradient(90deg, rgba(34, 211, 238, 0.16), rgba(139, 92, 246, 0.12));
    border: 1px solid rgba(34, 211, 238, 0.32);
    box-shadow: 0 0 14px rgba(34, 211, 238, 0.12);
}

/* Hero Banner */
.cl-hero {
    position: relative;
    padding: 1.45rem 1.65rem;
    border-radius: 16px;
    background:
        radial-gradient(circle at 92% 18%, rgba(139, 92, 246, 0.18), transparent 48%),
        radial-gradient(circle at 8% 85%, rgba(34, 211, 238, 0.14), transparent 46%),
        linear-gradient(135deg, rgba(16, 26, 48, 0.94), rgba(11, 16, 32, 0.88));
    border: 1px solid rgba(34, 211, 238, 0.28);
    box-shadow: 0 14px 36px rgba(2, 6, 23, 0.58), 0 0 28px rgba(59, 130, 246, 0.10);
    margin-bottom: 0.9rem;
    animation: clFadeInUp 0.32s ease-out;
}

.cl-hero-badge {
    display: inline-block;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #22D3EE;
    background: rgba(34, 211, 238, 0.12);
    border: 1px solid rgba(34, 211, 238, 0.30);
    padding: 0.22rem 0.70rem;
    border-radius: 999px;
    margin-bottom: 0.55rem;
}

.cl-hero h1 {
    margin: 0.1rem 0 0.35rem 0;
    font-size: clamp(1.45rem, 2.5vw, 2.0rem);
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.02em;
}

.cl-hero p {
    margin: 0;
    color: #CBD5E1;
    font-size: 1.0rem;
    line-height: 1.55;
    max-width: 78ch;
}

/* Brand lockup hero on Home Dashboard */
.cl-brand-hero {
    padding: 1.75rem 1.85rem;
    border-radius: 18px;
    background:
        radial-gradient(circle at 88% 18%, rgba(139, 92, 246, 0.24), transparent 45%),
        radial-gradient(circle at 12% 88%, rgba(34, 211, 238, 0.18), transparent 45%),
        linear-gradient(140deg, rgba(16, 26, 48, 0.96), rgba(11, 16, 32, 0.92));
    border: 1px solid rgba(34, 211, 238, 0.34);
    box-shadow: 0 18px 44px rgba(2, 6, 23, 0.65), 0 0 36px rgba(34, 211, 238, 0.10);
    margin-bottom: 1.0rem;
    animation: clFadeInUp 0.34s ease-out;
}

.cl-brand-lockup {
    display: flex;
    align-items: center;
    gap: 1rem;
    flex-wrap: wrap;
    margin-bottom: 0.85rem;
}

.cl-brand-name {
    font-size: 1.65rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #F8FAFC;
    line-height: 1.1;
}

.cl-brand-name span {
    background: linear-gradient(90deg, #22D3EE, #3B82F6 55%, #8B5CF6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.cl-brand-tagline {
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: #94A3B8;
    margin-top: 0.2rem;
}

.cl-hero-headline {
    font-size: clamp(1.65rem, 3vw, 2.35rem);
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.025em;
    margin: 0.15rem 0 0.35rem 0;
}

.cl-hero-support {
    font-size: 1.06rem;
    font-weight: 500;
    color: #22D3EE;
    margin: 0 0 0.55rem 0;
}

.cl-hero-desc {
    font-size: 0.96rem;
    line-height: 1.6;
    color: #CBD5E1;
    margin: 0;
    max-width: 74ch;
}

/* Animated score counter & circular gauge */
@property --cl-score-num {
    syntax: "<integer>";
    initial-value: 0;
    inherits: false;
}

@keyframes clCountUp {
    from { --cl-score-num: 0; }
    to   { --cl-score-num: var(--cl-target, 0); }
}

@keyframes clRingDraw {
    from { stroke-dashoffset: var(--cl-circ, 301.6); }
    to   { stroke-dashoffset: var(--cl-offset, 0); }
}

.cl-score-card {
    padding: 1.25rem 1.4rem;
    border-radius: 16px;
    background: linear-gradient(155deg, rgba(16, 26, 48, 0.92), rgba(11, 16, 32, 0.88));
    border: 1px solid var(--cl-accent-border, rgba(34, 211, 238, 0.38));
    box-shadow: 0 12px 32px rgba(2, 6, 23, 0.56), 0 0 24px var(--cl-accent-glow, rgba(34, 211, 238, 0.14));
    animation: clFadeInUp 0.35s ease-out;
}

.cl-gauge-wrap {
    display: flex;
    align-items: center;
    gap: 1.25rem;
    flex-wrap: wrap;
}

.cl-gauge-svg-box {
    position: relative;
    width: 116px;
    height: 116px;
    flex-shrink: 0;
}

.cl-gauge-ring-fg {
    stroke-dasharray: var(--cl-circ, 301.6);
    stroke-dashoffset: var(--cl-offset, 0);
    animation: clRingDraw 0.95s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.cl-score-number {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.75rem;
    font-weight: 700;
    color: var(--cl-accent, #22D3EE);
    counter-reset: clscore var(--cl-score-num);
    animation: clCountUp 0.85s ease-out forwards;
}

.cl-score-number::after {
    content: counter(clscore) "%";
}

.cl-progress-track {
    width: 100%;
    height: 9px;
    border-radius: 999px;
    background: rgba(30, 41, 59, 0.92);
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
    animation: clGrowBar 0.72s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

/* Wrapped quote box for original resume snippets (prevents mobile horizontal clipping) */
.cl-quote-box {
    padding: 0.75rem 0.95rem;
    border-radius: 10px;
    background: rgba(6, 9, 19, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.22);
    color: #E2E8F0;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.84rem;
    line-height: 1.5;
    white-space: pre-wrap;
    word-break: break-word;
}

/* Mobile responsiveness */
@media (max-width: 768px) {
    .cl-brand-hero, .cl-hero {
        padding: 1.1rem 1.05rem;
    }
    .cl-gauge-wrap {
        justify-content: center;
        text-align: center;
    }
}

/* Accessibility: honor reduced-motion settings */
@media (prefers-reduced-motion: reduce) {
    .cl-smoke-orb,
    .stMainBlockContainer,
    div[data-testid="stVerticalBlockBorderWrapper"],
    div[data-testid="stMetric"],
    .cl-hero,
    .cl-brand-hero,
    .cl-score-card,
    .cl-score-number,
    .cl-gauge-ring-fg,
    .cl-progress-fill {
        animation: none !important;
        transition: none !important;
    }
    .cl-score-number {
        --cl-score-num: var(--cl-target, 0);
    }
    .cl-gauge-ring-fg {
        stroke-dashoffset: var(--cl-offset, 0);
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
    """Inject lightweight SaaS glassmorphism CSS and atmospheric nebula backdrop."""
    st.html(GLOBAL_CSS + SMOKE_HTML)
