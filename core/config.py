"""Central configuration constants and transparent scoring parameters for CareerLens."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Deep Learning embedding model (CPU-friendly, ~22M params, 384-d embeddings)
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
LOCAL_MODEL_DIR: Path = PROJECT_ROOT / "models" / "all-MiniLM-L6-v2"
EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM: int = 384
EMBEDDING_BATCH_SIZE: int = 32

# CPU thread tuning: use physical-like half of logical threads, bounded [2, 6]
DEFAULT_TORCH_THREADS: int = min(6, max(2, (os.cpu_count() or 4) // 2))

# Chunking parameters (aligned to MiniLM's 256-wordpiece window)
MAX_CHUNK_WORDS: int = 110
CHUNK_OVERLAP_WORDS: int = 20
MIN_CHUNK_CHARS: int = 20

# Document parsing & scanned PDF detection thresholds
MIN_PDF_TEXT_CHARS: int = 80
MIN_CHARS_PER_PAGE: int = 40
MAX_UPLOAD_SIZE_MB: int = 10

# Transparent scoring weights (calibrated heuristic; evaluated in evaluation/run_evaluation.py)
WEIGHT_SEMANTIC_REQ: float = 0.55
WEIGHT_SKILL_COVERAGE: float = 0.35
WEIGHT_DOC_SIMILARITY: float = 0.10

# Requirement-level semantic cosine similarity bands (for normalized all-MiniLM-L6-v2 vectors)
REQ_STRONG_THRESHOLD: float = 0.50
REQ_PARTIAL_THRESHOLD: float = 0.30

# Skill partial-match semantic threshold (when exact alias is absent)
SKILL_SEMANTIC_PARTIAL_THRESHOLD: float = 0.40

# Overall percentage score bands (calibrated for beginner-friendly interpretation)
BAND_STRONG_MIN: float = 72.0
BAND_GOOD_MIN: float = 50.0
BAND_PARTIAL_MIN: float = 26.0


@dataclass(frozen=True)
class ScoreBand:
    """Plain-English interpretation for a numeric alignment score."""

    label: str
    color_token: str
    summary: str
    guidance: str


def interpret_overall_score(score_pct: float) -> ScoreBand:
    """Map a 0-100 alignment score to plain-English meaning and next-step guidance."""
    if score_pct >= BAND_STRONG_MIN:
        return ScoreBand(
            label="Strong Match",
            color_token="green",
            summary="Your resume aligns strongly with most of what this job asks for.",
            guidance="Fine-tune a few bullet points with measurable impact and start interview prep.",
        )
    if score_pct >= BAND_GOOD_MIN:
        return ScoreBand(
            label="Good Match",
            color_token="cyan",
            summary="Your resume has a good match with this job, with a few targeted gaps to close.",
            guidance="Review the missing/partial skills and update your resume wording where you have real experience.",
        )
    if score_pct >= BAND_PARTIAL_MIN:
        return ScoreBand(
            label="Partial Match",
            color_token="amber",
            summary="Your resume shares some relevant background, but several core requirements are missing or unclear.",
            guidance="Prioritize the top missing skills in Skill Gap Analysis and tailor your project descriptions.",
        )
    return ScoreBand(
        label="Low Match",
        color_token="rose",
        summary="Your current resume shows limited overlap with this specific role.",
        guidance="Check whether this role matches your target track or build foundational projects in the missing skills.",
    )
