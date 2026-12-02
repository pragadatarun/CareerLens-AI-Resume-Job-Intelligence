"""Reproducible evaluation runner comparing Sentence-BERT vs TF-IDF on manual benchmarks."""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from scipy.stats import spearmanr

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.baseline import compute_tfidf_baseline
from core.embeddings import clear_embedding_cache, get_embedding_model
from core.matcher import run_match_analysis
from core.parser import parse_job_description, parse_resume_text

BENCHMARK_PATH = Path(__file__).resolve().parent / "benchmark_cases.json"
REPORT_PATH = Path(__file__).resolve().parent / "latest_evaluation_report.json"


@dataclass
class CaseEvalResult:
    case_id: str
    profile_type: str
    expected_band: str
    expected_rank_group: int
    predicted_band: str
    overall_score: float
    semantic_score: float
    skill_score: float
    tfidf_score: float
    total_ms: float
    band_match: bool


def _short_band(label: str) -> str:
    return label.replace(" Match", "").strip()


def run_benchmark(benchmark_path: Path = BENCHMARK_PATH) -> dict[str, object]:
    """Execute the full evaluation benchmark on CPU and return real measured metrics."""
    cases = json.loads(benchmark_path.read_text(encoding="utf-8"))

    t0 = time.perf_counter()
    model = get_embedding_model()
    model_load_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    clear_embedding_cache()
    results: list[CaseEvalResult] = []

    for item in cases:
        resume = parse_resume_text(item["resume_text"], label=f"{item['case_id']}.txt")
        jd = parse_job_description(item["jd_text"])
        match = run_match_analysis(resume, jd, model=model)
        pred_band = _short_band(match.score_band.label)

        results.append(
            CaseEvalResult(
                case_id=item["case_id"],
                profile_type=item["profile_type"],
                expected_band=item["expected_band"],
                expected_rank_group=int(item["expected_rank_group"]),
                predicted_band=pred_band,
                overall_score=match.overall_score,
                semantic_score=match.semantic_score,
                skill_score=match.skill_score,
                tfidf_score=match.tfidf_baseline.document_similarity_pct,
                total_ms=match.timings_ms.get("total_ms", 0.0),
                band_match=(pred_band == item["expected_band"]),
            )
        )

    expected_ranks = [r.expected_rank_group for r in results]
    sbert_scores = [r.overall_score for r in results]
    tfidf_scores = [r.tfidf_score for r in results]

    sbert_spearman = round(float(spearmanr(expected_ranks, sbert_scores).statistic), 4)
    tfidf_spearman = round(float(spearmanr(expected_ranks, tfidf_scores).statistic), 4)

    band_means: dict[str, dict[str, float]] = {}
    for band in ("Strong", "Good", "Partial", "Low"):
        group = [r for r in results if r.expected_band == band]
        if group:
            band_means[band] = {
                "count": len(group),
                "mean_overall_score": round(sum(r.overall_score for r in group) / len(group), 1),
                "mean_semantic_score": round(sum(r.semantic_score for r in group) / len(group), 1),
                "mean_tfidf_score": round(sum(r.tfidf_score for r in group) / len(group), 1),
            }

    exact_band_acc = round(sum(1 for r in results if r.band_match) / len(results) * 100.0, 1)
    avg_latency_ms = round(sum(r.total_ms for r in results) / len(results), 2)

    report = {
        "total_cases": len(results),
        "model_load_ms": model_load_ms,
        "avg_case_latency_ms": avg_latency_ms,
        "exact_band_accuracy_pct": exact_band_acc,
        "sbert_spearman_rank_corr": sbert_spearman,
        "tfidf_spearman_rank_corr": tfidf_spearman,
        "band_means": band_means,
        "cases": [r.__dict__ for r in results],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_tfidf_only_sanity(benchmark_path: Path = BENCHMARK_PATH) -> list[dict[str, object]]:
    """Run TF-IDF baseline on benchmark pairs (used in tests even without model weights)."""
    cases = json.loads(benchmark_path.read_text(encoding="utf-8"))
    out: list[dict[str, object]] = []
    for item in cases:
        res = compute_tfidf_baseline(item["resume_text"], item["jd_text"])
        out.append(
            {
                "case_id": item["case_id"],
                "expected_band": item["expected_band"],
                "tfidf_pct": res.document_similarity_pct,
            }
        )
    return out


if __name__ == "__main__":
    summary = run_benchmark()
    print(json.dumps({k: v for k, v in summary.items() if k != "cases"}, indent=2))
