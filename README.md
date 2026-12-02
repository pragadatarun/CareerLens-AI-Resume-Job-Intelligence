# CareerLens — AI-Powered Resume & Job Intelligence System

![CareerLens Brand Banner](assets/branding/brand_preview.png)

**Live App:** https://careerlens-ai-resume-intelligence.streamlit.app/

CareerLens is a beginner-friendly, CPU-optimized Deep Learning & NLP application built with **Python**, **Streamlit**, **PyTorch**, **Sentence Transformers (`all-MiniLM-L6-v2`)**, and **Scikit-learn**. It helps college students, freshers, and experienced job seekers understand how well their resume aligns with a target job description—providing plain-English explanations, verifiable resume evidence, prioritized skill gap roadmaps, grounded resume improvements, and tailored interview preparation.

---

## Problem Statement

1. **Keyword-only ATS tools miss real meaning:** Classic keyword matching penalizes candidates who describe real work using valid synonyms (e.g., *"JSON HTTP web endpoints"* vs. *"RESTful microservices"*).
2. **Opaque AI scores give zero guidance:** Many career tools display a single arbitrary number without showing *why* it scored that way or what to improve next.
3. **Beginners need plain language:** First-year students and freshers are often confused by raw technical metrics like cosine similarity or TF-IDF weights.

## Proposed Solution

CareerLens combines **Sentence-BERT semantic embeddings (`all-MiniLM-L6-v2`)** with a **boundary-aware skill taxonomy** and a **Scikit-learn TF-IDF baseline comparator**:
- Every requirement match points back to the **exact section and snippet** in the user's resume.
- Plain-English summaries appear first, with expandable **"Technical Details"** for advanced users and reviewers.
- Runs 100% locally or on **Streamlit Community Cloud (CPU)** with **zero paid APIs** and privacy-first in-memory processing.

---

## System Architecture

```text
CareerLens/
├── .streamlit/config.toml        # Dark navy/cyan/violet theme & typography
├── streamlit_app.py              # Multipage entrypoint (st.navigation + session state)
├── requirements.txt              # CPU-compatible pinned dependencies
├── app_pages/                    # 8 modular Streamlit UI pages
│   ├── 01_home_dashboard.py      # Guided workflow, quick-start demo loader & saved history
│   ├── 02_resume_analyzer.py     # PDF/DOCX/TXT upload, OCR check, sections & skill evidence
│   ├── 03_jd_analyzer.py         # Required vs. preferred JD skill & responsibility extraction
│   ├── 04_resume_job_matching.py # SBERT semantic match, TF-IDF comparison & evidence viewer
│   ├── 05_skill_gap_analysis.py  # Matched / Partial / Missing skills & prioritized roadmap
│   ├── 06_resume_improvement.py  # Grounded bullet improvements (never fabricates metrics)
│   ├── 07_interview_prep.py      # Retrieval-based Technical, HR & Project interview prep
│   └── 08_about_careerlens.py    # Architecture, methodology, benchmarks & viva reference
├── core/                         # Pure Python backend (no Streamlit imports)
│   ├── config.py                 # Model config, thread tuning, calibrated scoring weights
│   ├── parser.py                 # PyMuPDF PDF, python-docx table/paragraph & TXT parsers
│   ├── skills.py                 # Canonical taxonomy, aliases & short-token ambiguity guards
│   ├── embeddings.py             # Singleton CPU model loader + SHA-256 vector cache
│   ├── baseline.py               # Scikit-learn TF-IDF cosine baseline comparator
│   ├── matcher.py                # Requirement-level SBERT matching & transparent scoring
│   ├── advisor.py                # Grounded resume advisor & interview question retriever
│   └── profiler.py               # Stage-by-stage millisecond latency instrumentation
├── storage/db.py                 # Consent-gated SQLite summary persistence & wipe control
├── ui/                           # Glassmorphism CSS, reduced-motion backdrop & guidance
├── data/sample_resumes_jds.py    # 5 clearly labeled demonstration profiles
├── evaluation/                   # 12 manually reviewed test pairs & benchmark runner
└── tests/                        # Pytest unit, model, and AppTest UI suite
```

---

## Technology Stack & Deep Learning Model

- **Language & UI:** Python `3.13`, Streamlit `1.68.0`, Altair `6.3.0`, Pandas `3.1.2`
- **Deep Learning & NLP:** PyTorch `2.15.0+cpu`, Sentence Transformers `6.3.0`, Transformers `5.25.0`, Scikit-learn `1.9.1`, NumPy `2.5.5`, SciPy `1.18.1`
- **Model:** `sentence-transformers/all-MiniLM-L6-v2` (~22M parameters, 384-dimensional L2-normalized sentence embeddings, CPU inference; auto-downloaded & cached via `@st.cache_resource` when not stored locally)
- **Document Parsing:** PyMuPDF (`1.28.2`), `python-docx` (`1.2.0`)
- **Storage & Testing:** SQLite (stdlib, auto-initialized at runtime), `pytest` (`9.2.0`), `streamlit.testing.v1.AppTest`

### NLP Workflow

1. **Extract & Clean:** Read PDF/DOCX/TXT, preserve bullets and reading-order tables, and flag scanned/image-only PDFs needing OCR.
2. **Section & Chunk:** Segment resumes into canonical sections (`summary`, `skills`, `experience`, `projects`, `education`, `certifications`, `achievements`) and crisp bullet-level chunks (`<= 110` words).
3. **Normalize Skills:** Map aliases (`sklearn` -> `Scikit-learn`, `ML` -> `Machine Learning`, `Postgres` -> `PostgreSQL`) while guarding ambiguous tokens (`C`, `R`, `Go`, `AI`).
4. **Embed & Match:** Batch-encode resume chunks and job requirements once on CPU using `all-MiniLM-L6-v2` with SHA-256 content-hash caching, then compute requirement-level cosine similarity and weighted skill coverage (`55%` semantic requirement alignment + `35%` weighted skill coverage + `10%` full-document context).
5. **Baseline & Advise:** Compare against Scikit-learn TF-IDF, prioritize skill gaps, detect weak action verbs / missing metrics without inventing facts, and retrieve tailored interview questions.

---

## Installation & Local Run

```bash
# 1. Clone the repository
git clone https://github.com/pragadatarun/CareerLens-AI-Resume-Job-Intelligence.git
cd CareerLens-AI-Resume-Job-Intelligence

# 2. Create virtual environment and install CPU dependencies
python -m venv venv
# Windows PowerShell: .\venv\Scripts\Activate.ps1
# Linux / macOS:     source venv/bin/activate
pip install -r requirements.txt

# 3. Launch CareerLens
streamlit run streamlit_app.py
```

---

## Streamlit Community Cloud Deployment

1. Push this repository to GitHub (`main` branch).
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with GitHub.
3. Click **Create app** -> select repository `CareerLens-AI-Resume-Job-Intelligence`, branch `main`, and main file path `streamlit_app.py`.
4. Click **Deploy** — `all-MiniLM-L6-v2` downloads automatically on first boot and stays cached via `@st.cache_resource`, and SQLite initializes automatically on demand.

---

## Testing & Evaluation

### Run Automated Test Suite

```bash
python -m pytest tests -v
```

### Run Evaluation Benchmark (`all-MiniLM-L6-v2` vs. TF-IDF)

```bash
python evaluation/run_evaluation.py
```

Measured results on the 12-case manually reviewed benchmark:
- **Rank Correlation (Spearman):** Sentence-BERT `0.9716` vs. TF-IDF `0.9517`
- **Mean Overall Score by Ground-Truth Band:** Strong `87.7%` | Good `64.2%` | Partial `15.8%` | Low `6.4%`
- **Mean TF-IDF Score by Ground-Truth Band:** Strong `24.1%` | Good `11.6%` | Partial `2.7%` | Low `0.8%`
- **Exact Band Classification Accuracy:** `66.7%` (8/12)
- **CPU Inference Latency:** Average `248.25 ms` per resume–JD analysis after initial model load.

---

## Privacy, Limitations & Future Enhancements

### Privacy
- Resumes and embeddings stay strictly in local memory during your active session and are **never** written to disk by default.
- Raw resume text and personal contact details are never saved or logged.
- Optional history saving in SQLite requires explicit opt-in consent and stores only job title, numeric scores, and skill counts; users can wipe memory or saved summaries in one click from the sidebar.

### Known Limitations
- **Not a hiring predictor:** Alignment scores measure resume-to-job text and skill overlap—not interview or hiring probability.
- **Calibrated heuristics:** Scoring weights (`0.55 / 0.35 / 0.10`) and thresholds (`0.50` strong, `0.30` partial) are transparent engineering heuristics rather than universal constants.
- **Scanned PDFs:** Image-only PDFs require external OCR before text can be extracted (CareerLens detects and warns when OCR is needed).
- **Cross-track partial cases:** Career switchers (e.g., Java Backend to NLP Data Science) share engineering habits but few target skills, scoring conservatively (`~15–20%`).

### Future Enhancements
- Optional local OCR integration (`pytesseract` / `easyocr`) for scanned PDF resumes.
- Optional `cross-encoder/ms-marco-MiniLM-L-6-v2` re-ranking experiment for top-k requirement pairs.
- User-editable custom skill taxonomy JSON import.
