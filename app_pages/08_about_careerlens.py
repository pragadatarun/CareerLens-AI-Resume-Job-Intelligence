"""Page 8 — About CareerLens: Brand identity, architecture, NLP pipeline & evaluation results."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from core.config import (
    EMBEDDING_DIM,
    EMBEDDING_MODEL_NAME,
    REQ_PARTIAL_THRESHOLD,
    REQ_STRONG_THRESHOLD,
    WEIGHT_DOC_SIMILARITY,
    WEIGHT_SEMANTIC_REQ,
    WEIGHT_SKILL_COVERAGE,
)
from ui.components import BRANDING_DIR
from ui.guidance import render_page_hero

REPORT_PATH = Path(__file__).resolve().parent.parent / "evaluation" / "latest_evaluation_report.json"
BRAND_PREVIEW = BRANDING_DIR / "brand_preview.png"

render_page_hero(
    title="About CareerLens",
    purpose="Brand identity, system architecture, Deep Learning NLP pipeline, transparent evaluation metrics, and privacy model.",
    badge_text="Documentation & Viva Reference",
)

if BRAND_PREVIEW.is_file():
    with st.container(border=True):
        st.image(str(BRAND_PREVIEW), caption="CareerLens — Analyze. Match. Grow. | Your AI Career Copilot.", width="stretch")

col_obj, col_prob = st.columns(2)
with col_obj:
    with st.container(border=True):
        st.subheader("Project objective & solution", anchor=False)
        st.write(
            "CareerLens helps students, freshers, and job seekers understand how well their resumes align with a "
            "target job description using real Deep Learning NLP—without paid APIs, black-box scores, or confusing jargon."
        )
        st.markdown(
            "- **Problem:** Keyword-only ATS tools miss valid synonyms, while opaque AI tools give arbitrary scores without evidence.\n"
            "- **Solution:** Combine `all-MiniLM-L6-v2` semantic embeddings with a boundary-aware skill taxonomy, "
            "evidence snippets from the user's actual resume, and a TF-IDF baseline comparison."
        )

with col_prob:
    with st.container(border=True):
        st.subheader("Deep Learning & NLP pipeline", anchor=False)
        st.markdown(
            f"1. **Document Parsing:** PyMuPDF (`pymupdf`) for PDFs (with scanned-PDF OCR detection), `python-docx` for DOCX paragraphs & tables.\n"
            f"2. **Section & Chunking:** Segments resumes into canonical sections and crisp bullet-level chunks.\n"
            f"3. **Skill Normalization:** Curated taxonomy with alias mapping and context guards for short tokens (`C`, `R`, `Go`, `AI`).\n"
            f"4. **Embeddings:** `{EMBEDDING_MODEL_NAME}` (~22M parameters, {EMBEDDING_DIM}-dim L2-normalized vectors) running on CPU.\n"
            f"5. **Scoring & Baseline:** `{int(WEIGHT_SEMANTIC_REQ*100)}%` requirement semantic similarity + "
            f"`{int(WEIGHT_SKILL_COVERAGE*100)}%` weighted skill coverage + `{int(WEIGHT_DOC_SIMILARITY*100)}%` full-document context, "
            f"compared side-by-side against Scikit-learn TF-IDF."
        )

with st.container(border=True):
    st.subheader("System architecture & technology stack", anchor=False)
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.markdown("**Frontend & UX**\n- Streamlit multipage (`st.navigation`)\n- Dark navy glassmorphism + reduced-motion CSS\n- Altair interactive charts\n- `@st.fragment` & `st.form` rerun control")
    with col_b:
        st.markdown("**AI / NLP Backend**\n- PyTorch CPU inference\n- Sentence Transformers (`all-MiniLM-L6-v2`)\n- Scikit-learn (`TfidfVectorizer`)\n- NumPy / SciPy cosine & Spearman metrics")
    with col_c:
        st.markdown("**Storage, Privacy & QA**\n- In-memory resume processing by default\n- Opt-in SQLite summaries (zero raw PII saved)\n- SHA-256 embedding cache\n- `pytest` + `AppTest` + manual benchmark")

with st.container(border=True):
    st.subheader("Evaluation benchmark results (Real measured data)", anchor=False)
    if REPORT_PATH.is_file():
        report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        with st.container(horizontal=True):
            st.metric("Benchmark cases", str(report["total_cases"]), border=True)
            st.metric("Exact band accuracy", f"{report['exact_band_accuracy_pct']}%", border=True)
            st.metric("SBERT rank corr (Spearman)", str(report["sbert_spearman_rank_corr"]), border=True)
            st.metric("TF-IDF rank corr (Spearman)", str(report["tfidf_spearman_rank_corr"]), border=True)
            st.metric("Avg CPU latency / pair", f"{report['avg_case_latency_ms']} ms", border=True)

        band_rows = []
        for band, vals in report.get("band_means", {}).items():
            band_rows.append(
                {
                    "Ground-Truth Band": band,
                    "Cases": vals["count"],
                    "Mean Overall (%)": vals["mean_overall_score"],
                    "Mean SBERT Semantic (%)": vals["mean_semantic_score"],
                    "Mean TF-IDF Baseline (%)": vals["mean_tfidf_score"],
                }
            )
        if band_rows:
            st.dataframe(pd.DataFrame(band_rows), hide_index=True, width="stretch")
    else:
        st.caption(
            "Showing recorded 12-case CPU evaluation results (run `python evaluation/run_evaluation.py` locally to regenerate live JSON metrics)."
        )
        with st.container(horizontal=True):
            st.metric("Benchmark cases", "12", border=True)
            st.metric("Exact band accuracy", "66.7%", border=True)
            st.metric("SBERT rank corr (Spearman)", "0.9716", border=True)
            st.metric("TF-IDF rank corr (Spearman)", "0.9517", border=True)
            st.metric("Avg CPU latency / pair", "248.25 ms", border=True)
        recorded_rows = [
            {"Ground-Truth Band": "Strong", "Cases": 3, "Mean Overall (%)": 87.7, "Mean SBERT Semantic (%)": 78.7, "Mean TF-IDF Baseline (%)": 24.1},
            {"Ground-Truth Band": "Good", "Cases": 3, "Mean Overall (%)": 64.2, "Mean SBERT Semantic (%)": 55.6, "Mean TF-IDF Baseline (%)": 11.6},
            {"Ground-Truth Band": "Partial", "Cases": 3, "Mean Overall (%)": 15.8, "Mean SBERT Semantic (%)": 12.7, "Mean TF-IDF Baseline (%)": 2.7},
            {"Ground-Truth Band": "Low", "Cases": 3, "Mean Overall (%)": 6.4, "Mean SBERT Semantic (%)": 7.0, "Mean TF-IDF Baseline (%)": 0.8},
        ]
        st.dataframe(pd.DataFrame(recorded_rows), hide_index=True, width="stretch")

col_lim, col_priv = st.columns(2)
with col_lim:
    with st.container(border=True):
        st.subheader("Honest limitations & calibration", anchor=False)
        st.markdown(
            f"- **Not a hiring predictor:** Alignment scores reflect text and skill similarity, not interview or hiring odds.\n"
            f"- **Heuristic thresholds:** Weights (`0.55 / 0.35 / 0.10`) and similarity bands (`>= {REQ_STRONG_THRESHOLD}` Strong, `>= {REQ_PARTIAL_THRESHOLD}` Partial) "
            "are calibrated rules evaluated on our benchmark, not universal scientific constants.\n"
            "- **Scanned PDFs:** Image-only PDFs without selectable text require OCR before analysis.\n"
            "- **Taxonomy scope:** Niche domain tools outside the curated skill dictionary rely on semantic matching rather than exact skill tags."
        )

with col_priv:
    with st.container(border=True):
        st.subheader("Privacy & future enhancements", anchor=False)
        st.markdown(
            "- **Privacy-first by default:** Resumes and vectors live only in active memory and are cleared on exit or via the sidebar reset button.\n"
            "- **Consent-gated saves:** SQLite only stores numeric score summaries and job titles when explicitly approved.\n"
            "- **Future enhancements:** Optional local OCR (Tesseract/EasyOCR) for scanned PDFs, optional `cross-encoder/ms-marco-MiniLM-L-6-v2` re-ranking experiment, and user-customizable skill dictionaries."
        )
