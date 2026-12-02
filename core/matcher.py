"""Evidence-backed Sentence-BERT Resume-Job matching engine with transparent scoring."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from core.baseline import TfidfComparisonResult, compute_tfidf_baseline
from core.config import (
    REQ_PARTIAL_THRESHOLD,
    REQ_STRONG_THRESHOLD,
    SKILL_SEMANTIC_PARTIAL_THRESHOLD,
    WEIGHT_DOC_SIMILARITY,
    WEIGHT_SEMANTIC_REQ,
    WEIGHT_SKILL_COVERAGE,
    ScoreBand,
    interpret_overall_score,
)
from core.embeddings import cosine_similarity_matrix, encode_texts
from core.parser import ParsedJobDescription, ParsedResume, TextChunk
from core.profiler import PipelineProfiler
from core.skills import (
    ExtractedSkill,
    SkillGapReport,
    build_skill_gap_report,
    extract_jd_skills,
    extract_skills_from_sections,
)


@dataclass(frozen=True)
class RequirementMatch:
    """Alignment result for one job requirement backed by the best resume chunk."""

    req_id: str
    requirement_text: str
    category: str  # "required" | "preferred" | "responsibility"
    weight: float
    similarity: float
    status: str  # "strong" | "partial" | "missing"
    plain_explanation: str
    best_resume_section: str
    evidence_snippet: str


@dataclass
class MatchAnalysisResult:
    """Complete, explainable result of matching a resume against a job description."""

    job_title: str
    overall_score: float
    semantic_score: float
    skill_score: float
    doc_similarity_score: float
    score_band: ScoreBand
    tfidf_baseline: TfidfComparisonResult
    requirement_matches: list[RequirementMatch]
    strong_matches: list[RequirementMatch]
    partial_matches: list[RequirementMatch]
    missing_requirements: list[RequirementMatch]
    resume_skills: dict[str, ExtractedSkill]
    jd_skills: dict[str, ExtractedSkill]
    skill_gap: SkillGapReport
    timings_ms: dict[str, float]
    cache_hits: int
    cache_misses: int
    scoring_formula_note: str = field(default="")


def _classify_requirement_similarity(sim: float) -> tuple[str, str]:
    if sim >= REQ_STRONG_THRESHOLD:
        return (
            "strong",
            "Your resume shows strong supporting experience for this requirement.",
        )
    if sim >= REQ_PARTIAL_THRESHOLD:
        return (
            "partial",
            "Your resume has a partial or indirect match—consider making this skill/project clearer.",
        )
    return (
        "missing",
        "Little or no supporting evidence was found for this requirement in your resume.",
    )


def _calibrate_semantic_pct(weighted_cosine: float) -> float:
    """Map raw MiniLM cosine similarity [0.12..0.72] smoothly onto [0..100] without inflation."""
    # MiniLM cosine on unrelated English career text sits around ~0.08-0.16;
    # strong bullet-to-requirement alignments typically reach ~0.58-0.75.
    clamped = max(0.0, min(1.0, weighted_cosine))
    scaled = (clamped - 0.12) / (0.72 - 0.12)
    return round(max(0.0, min(1.0, scaled)) * 100.0, 1)


def run_match_analysis(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    *,
    model=None,
) -> MatchAnalysisResult:
    """Run full NLP + Sentence-BERT + TF-IDF matching and explainability pipeline."""
    profiler = PipelineProfiler()

    # 1. Skill extraction on both resume and JD
    with profiler.measure("skill_extract_ms", "Canonical skill & alias extraction"):
        resume_skills = extract_skills_from_sections(resume.sections, resume.raw_text)
        jd_skills, jd_importance = extract_jd_skills(
            jd.mandatory_requirements,
            jd.preferred_requirements,
            jd.responsibilities,
            jd.raw_text,
        )

    # 2. Batch Sentence-BERT embeddings (resume chunks + JD requirements + skill probes + doc summaries)
    resume_chunks: list[TextChunk] = resume.chunks or [
        TextChunk("chunk_1", "resume", resume.raw_text[:1500], len(resume.raw_text.split()))
    ]
    chunk_texts = [c.text for c in resume_chunks]
    req_texts = [r.text for r in jd.requirements] or [jd.raw_text[:1000]]

    # Missing/candidate skill semantic probes to catch implicit context for partial skill matches
    candidate_missing_skills = [c for c in jd_skills if c not in resume_skills]
    skill_probe_texts = [
        f"Experience with {cname} in software or data projects" for cname in candidate_missing_skills
    ]

    resume_doc_summary = resume.raw_text[:1800]
    jd_doc_summary = jd.raw_text[:1800]

    all_texts = [
        *chunk_texts,
        *req_texts,
        *skill_probe_texts,
        resume_doc_summary,
        jd_doc_summary,
    ]

    with profiler.measure("embed_ms", f"Batch encode {len(all_texts)} texts on CPU"):
        all_vecs, hits, misses = encode_texts(all_texts, model=model, use_cache=True)
        profiler.cache_hits = hits
        profiler.cache_misses = misses

    n_chunks = len(chunk_texts)
    n_reqs = len(req_texts)
    n_probes = len(skill_probe_texts)

    chunk_vecs = all_vecs[:n_chunks]
    req_vecs = all_vecs[n_chunks : n_chunks + n_reqs]
    probe_vecs = all_vecs[n_chunks + n_reqs : n_chunks + n_reqs + n_probes]
    res_doc_vec = all_vecs[-2:-1]
    jd_doc_vec = all_vecs[-1:]

    # 3. Requirement-level cosine similarity & evidence lookup
    with profiler.measure("match_ms", "Requirement alignment & skill gap scoring"):
        sim_matrix = cosine_similarity_matrix(req_vecs, chunk_vecs)
        req_matches: list[RequirementMatch] = []
        weighted_sim_sum = 0.0
        total_req_weight = 0.0

        for r_idx, req in enumerate(jd.requirements):
            row = sim_matrix[r_idx]
            best_c_idx = int(np.argmax(row))
            best_sim = float(max(0.0, row[best_c_idx]))
            best_chunk = resume_chunks[best_c_idx]
            status, plain_exp = _classify_requirement_similarity(best_sim)

            req_matches.append(
                RequirementMatch(
                    req_id=req.req_id,
                    requirement_text=req.text,
                    category=req.category,
                    weight=req.weight,
                    similarity=round(best_sim, 4),
                    status=status,
                    plain_explanation=plain_exp,
                    best_resume_section=best_chunk.section,
                    evidence_snippet=best_chunk.text[:280],
                )
            )
            weighted_sim_sum += best_sim * req.weight
            total_req_weight += req.weight

        avg_req_cosine = weighted_sim_sum / total_req_weight if total_req_weight > 0 else 0.0
        semantic_score_pct = _calibrate_semantic_pct(avg_req_cosine)

        doc_cos = float(max(0.0, cosine_similarity_matrix(res_doc_vec, jd_doc_vec)[0, 0]))
        doc_similarity_pct = _calibrate_semantic_pct(doc_cos)

        # Skill semantic fallback scores for skills not directly matched by alias
        semantic_skill_scores: dict[str, tuple[float, str]] = {}
        if n_probes > 0:
            probe_sim = cosine_similarity_matrix(probe_vecs, chunk_vecs)
            for p_idx, cname in enumerate(candidate_missing_skills):
                best_c_idx = int(np.argmax(probe_sim[p_idx]))
                best_p_sim = float(max(0.0, probe_sim[p_idx, best_c_idx]))
                semantic_skill_scores[cname] = (best_p_sim, resume_chunks[best_c_idx].text)

        skill_gap = build_skill_gap_report(
            resume_skills=resume_skills,
            jd_skills=jd_skills,
            jd_importance=jd_importance,
            semantic_skill_scores=semantic_skill_scores,
            semantic_partial_threshold=SKILL_SEMANTIC_PARTIAL_THRESHOLD,
        )

        # If JD contained no explicit taxonomy skills, fall back cleanly to semantic requirement score
        effective_skill_score = (
            skill_gap.skill_score_pct if len(jd_skills) > 0 else semantic_score_pct
        )

        overall_score = round(
            WEIGHT_SEMANTIC_REQ * semantic_score_pct
            + WEIGHT_SKILL_COVERAGE * effective_skill_score
            + WEIGHT_DOC_SIMILARITY * doc_similarity_pct,
            1,
        )
        overall_score = max(0.0, min(100.0, overall_score))

    # 4. TF-IDF baseline comparison
    with profiler.measure("tfidf_ms", "Scikit-learn TF-IDF baseline"):
        tfidf_res = compute_tfidf_baseline(resume.raw_text, jd.raw_text)

    strong_matches = [m for m in req_matches if m.status == "strong"]
    partial_matches = [m for m in req_matches if m.status == "partial"]
    missing_reqs = [m for m in req_matches if m.status == "missing"]

    formula_note = (
        f"Overall Score = {int(WEIGHT_SEMANTIC_REQ * 100)}% Requirement Semantic Alignment "
        f"({semantic_score_pct:.1f}%) + {int(WEIGHT_SKILL_COVERAGE * 100)}% Weighted Skill Coverage "
        f"({effective_skill_score:.1f}%) + {int(WEIGHT_DOC_SIMILARITY * 100)}% Full-Document Context "
        f"({doc_similarity_pct:.1f}%). Note: This measures resume-to-job text alignment, NOT hiring probability."
    )

    return MatchAnalysisResult(
        job_title=jd.job_title,
        overall_score=overall_score,
        semantic_score=semantic_score_pct,
        skill_score=effective_skill_score,
        doc_similarity_score=doc_similarity_pct,
        score_band=interpret_overall_score(overall_score),
        tfidf_baseline=tfidf_res,
        requirement_matches=req_matches,
        strong_matches=strong_matches,
        partial_matches=partial_matches,
        missing_requirements=missing_reqs,
        resume_skills=resume_skills,
        jd_skills=jd_skills,
        skill_gap=skill_gap,
        timings_ms=profiler.as_dict(),
        cache_hits=profiler.cache_hits,
        cache_misses=profiler.cache_misses,
        scoring_formula_note=formula_note,
    )
