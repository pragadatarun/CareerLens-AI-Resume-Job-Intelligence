"""Skill extraction, alias normalization, ambiguity guarding, and skill-gap ranking."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SkillSpec:
    """Canonical skill definition with aliases, category, and ambiguity rules."""

    canonical: str
    category: str
    aliases: tuple[str, ...]
    short_ambiguous: bool = False
    case_sensitive_aliases: tuple[str, ...] = ()
    context_hints: tuple[str, ...] = ()
    learning_tip: str = ""
    siblings: tuple[str, ...] = ()


# Maintained local taxonomy covering student, fresher, and experienced software/data/AI roles
SKILL_TAXONOMY: tuple[SkillSpec, ...] = (
    # Programming Languages
    SkillSpec("Python", "Programming Languages", ("python", "python3"), learning_tip="Master core syntax, list/dict comprehensions, OOP, and virtual environments."),
    SkillSpec("Java", "Programming Languages", ("java", "core java", "java 8", "java 17"), learning_tip="Practice OOP, Collections framework, exception handling, and Spring basics."),
    SkillSpec("JavaScript", "Programming Languages", ("javascript", "ecmascript", "es6", "js"), short_ambiguous=True, case_sensitive_aliases=("JS",), context_hints=("web", "frontend", "react", "node", "html", "css", "typescript", "browser", "dom"), learning_tip="Focus on async/await, closures, DOM APIs, and modern ES6+ features."),
    SkillSpec("TypeScript", "Programming Languages", ("typescript", "ts"), short_ambiguous=True, case_sensitive_aliases=("TS",), context_hints=("javascript", "react", "angular", "next", "node", "frontend", "type"), learning_tip="Practice interfaces, generics, and strict typing in React or Node projects."),
    SkillSpec("C++", "Programming Languages", ("c++", "cpp"), learning_tip="Strengthen STL containers, pointers/references, and OOP design."),
    SkillSpec("C", "Programming Languages", ("c language", "c programming"), short_ambiguous=True, case_sensitive_aliases=("C",), context_hints=("c++", "embedded", "linux", "kernel", "pointer", "gcc", "programming", "python", "java", "skills"), learning_tip="Understand pointers, memory allocation, and data structures in C."),
    SkillSpec("C#", "Programming Languages", ("c#", "c-sharp", "csharp"), learning_tip="Build REST APIs or desktop tools using C# and .NET."),
    SkillSpec("Go", "Programming Languages", ("golang",), short_ambiguous=True, case_sensitive_aliases=("Go",), context_hints=("golang", "backend", "microservice", "kubernetes", "docker", "api", "concurrency", "python", "java", "rust", "skills"), learning_tip="Learn goroutines, channels, and Go's standard HTTP library."),
    SkillSpec("R", "Programming Languages", ("r programming", "r language", "rstudio"), short_ambiguous=True, case_sensitive_aliases=("R",), context_hints=("python", "sql", "statistics", "statistical", "ggplot", "dplyr", "data", "analytics", "tableau", "skills"), learning_tip="Practice data frames, tidyverse/dplyr, and statistical plotting in RStudio."),
    SkillSpec("Structured Query Language (SQL)", "Databases & Querying", ("sql", "structured query language", "t-sql", "pl/sql"), siblings=("PostgreSQL", "MySQL", "SQLite"), learning_tip="Practice JOINs, GROUP BY, CTEs, window functions, and query indexing."),

    # AI / ML / Data Science
    SkillSpec("Machine Learning", "AI & Machine Learning", ("machine learning", "ml"), short_ambiguous=True, case_sensitive_aliases=("ML",), context_hints=("scikit", "model", "training", "regression", "classification", "ai", "deep learning", "python", "data"), siblings=("Deep Learning", "Scikit-learn"), learning_tip="Build end-to-end train/validation pipelines with scikit-learn and explain evaluation metrics."),
    SkillSpec("Deep Learning", "AI & Machine Learning", ("deep learning", "dl", "neural networks", "neural network"), short_ambiguous=True, case_sensitive_aliases=("DL",), context_hints=("pytorch", "tensorflow", "keras", "cnn", "transformer", "neural", "ai", "machine learning"), siblings=("PyTorch", "TensorFlow", "Machine Learning"), learning_tip="Understand backpropagation, loss functions, regularization, and PyTorch training loops."),
    SkillSpec("Natural Language Processing", "AI & Machine Learning", ("natural language processing", "nlp", "text mining", "text analytics"), siblings=("Transformers", "Sentence Transformers"), learning_tip="Practice tokenization, TF-IDF, embeddings, and text classification/retrieval."),
    SkillSpec("Artificial Intelligence", "AI & Machine Learning", ("artificial intelligence",), short_ambiguous=True, case_sensitive_aliases=("AI",), context_hints=("machine learning", "deep learning", "nlp", "llm", "neural", "generative", "model", "data", "assistant", "chatbot", "agent", "vision", "analytics", "automation", "python", "software"), learning_tip="Connect AI concepts to concrete applied projects like search, classification, or vision."),
    SkillSpec("PyTorch", "AI & Machine Learning", ("pytorch", "torch"), siblings=("TensorFlow", "Deep Learning"), learning_tip="Practice tensors, Dataset/DataLoader, autograd, and inference optimization."),
    SkillSpec("TensorFlow", "AI & Machine Learning", ("tensorflow", "keras"), siblings=("PyTorch", "Deep Learning"), learning_tip="Learn Keras Sequential/Functional APIs and model saving/exporting."),
    SkillSpec("Hugging Face Transformers", "AI & Machine Learning", ("hugging face", "huggingface", "transformers"), siblings=("Natural Language Processing", "Sentence Transformers"), learning_tip="Load pretrained encoders, inspect tokenizers, and run batched inference."),
    SkillSpec("Sentence Transformers", "AI & Machine Learning", ("sentence-transformers", "sentence transformers", "sbert", "semantic embeddings", "sentence embeddings"), siblings=("Hugging Face Transformers", "Natural Language Processing"), learning_tip="Use bi-encoders for semantic search and cosine similarity ranking."),
    SkillSpec("Scikit-learn", "AI & Machine Learning", ("scikit-learn", "sklearn", "scikit learn"), siblings=("Machine Learning",), learning_tip="Master Pipelines, ColumnTransformer, TF-IDF, and cross-validation."),
    SkillSpec("Large Language Models (LLMs)", "AI & Machine Learning", ("llm", "llms", "large language model", "large language models", "rag", "retrieval augmented generation"), siblings=("Natural Language Processing", "Hugging Face Transformers"), learning_tip="Understand prompting, retrieval-augmented generation (RAG), and hallucination guardrails."),
    SkillSpec("Computer Vision", "AI & Machine Learning", ("computer vision", "opencv", "yolo", "image classification", "object detection"), learning_tip="Build image preprocessing and detection/classification pipelines with OpenCV or PyTorch."),

    # Data Analysis & BI
    SkillSpec("Pandas", "Data & Analytics", ("pandas",), siblings=("NumPy", "Data Analysis"), learning_tip="Practice groupby, merge/join, missing-value handling, and vectorized operations."),
    SkillSpec("NumPy", "Data & Analytics", ("numpy",), siblings=("Pandas",), learning_tip="Learn array broadcasting, matrix operations, and cosine/dot-product math."),
    SkillSpec("Data Visualization", "Data & Analytics", ("data visualization", "matplotlib", "seaborn", "plotly", "altair", "vega-lite"), siblings=("Tableau", "Power BI"), learning_tip="Focus on choosing clear charts (bar, line, scatter) and storytelling with metrics."),
    SkillSpec("Data Analysis", "Data & Analytics", ("data analysis", "exploratory data analysis", "eda", "data cleaning", "data wrangling"), siblings=("Pandas", "Structured Query Language (SQL)"), learning_tip="Show measurable findings from cleaning and analyzing real datasets."),
    SkillSpec("Statistics & Probability", "Data & Analytics", ("statistics", "statistical analysis", "hypothesis testing", "a/b testing", "probability"), learning_tip="Review p-values, confidence intervals, distributions, and A/B test design."),
    SkillSpec("Power BI", "Data & Analytics", ("power bi", "powerbi"), siblings=("Tableau", "Data Visualization"), learning_tip="Build an interactive multi-page dashboard with DAX measures and clean KPIs."),
    SkillSpec("Tableau", "Data & Analytics", ("tableau",), siblings=("Power BI", "Data Visualization"), learning_tip="Practice calculated fields, filters, and executive summary dashboards."),
    SkillSpec("Microsoft Excel", "Data & Analytics", ("excel", "ms excel", "microsoft excel", "pivot tables", "vlookup", "xlookup"), learning_tip="Learn PivotTables, XLOOKUP/INDEX-MATCH, and data validation."),

    # Web & Backend Development
    SkillSpec("HTML & CSS", "Web & Frontend", ("html", "html5", "css", "css3", "tailwind", "tailwind css"), learning_tip="Build responsive layouts with Flexbox/Grid and accessible semantic HTML."),
    SkillSpec("React", "Web & Frontend", ("react", "reactjs", "react.js", "next.js", "nextjs"), learning_tip="Practice hooks (useState, useEffect), component state, and API integration."),
    SkillSpec("Streamlit", "Web & Frontend", ("streamlit",), learning_tip="Structure multipage apps with caching, session state, and clean layouts."),
    SkillSpec("Node.js", "Backend & APIs", ("node.js", "nodejs", "express", "express.js", "expressjs"), learning_tip="Build REST endpoints with Express, middleware, and async error handling."),
    SkillSpec("FastAPI", "Backend & APIs", ("fastapi",), siblings=("Flask", "Django", "REST APIs"), learning_tip="Practice Pydantic schemas, dependency injection, and OpenAPI docs."),
    SkillSpec("Flask", "Backend & APIs", ("flask",), siblings=("FastAPI", "Django", "REST APIs"), learning_tip="Build modular blueprints, request validation, and clean JSON error responses."),
    SkillSpec("Django", "Backend & APIs", ("django", "django rest framework", "drf"), siblings=("FastAPI", "Flask"), learning_tip="Learn Django ORM, migrations, authentication, and REST serializers."),
    SkillSpec("Spring Boot", "Backend & APIs", ("spring boot", "springboot", "spring framework"), learning_tip="Practice REST controllers, JPA repositories, and dependency injection."),
    SkillSpec("REST APIs", "Backend & APIs", ("rest api", "rest apis", "restful api", "restful apis", "restful services", "api development", "web apis"), learning_tip="Understand HTTP methods, status codes, pagination, auth tokens, and JSON contracts."),

    # Databases
    SkillSpec("PostgreSQL", "Databases & Querying", ("postgresql", "postgres"), siblings=("Structured Query Language (SQL)", "MySQL"), learning_tip="Practice schema design, foreign keys, EXPLAIN ANALYZE, and indexing."),
    SkillSpec("MySQL", "Databases & Querying", ("mysql",), siblings=("Structured Query Language (SQL)", "PostgreSQL"), learning_tip="Build normalized schemas and optimize JOIN-heavy queries."),
    SkillSpec("SQLite", "Databases & Querying", ("sqlite", "sqlite3"), siblings=("Structured Query Language (SQL)",), learning_tip="Use parameterized queries, transactions, and lightweight local indexes."),
    SkillSpec("MongoDB", "Databases & Querying", ("mongodb", "mongo", "nosql"), learning_tip="Understand document modeling, aggregation pipelines, and indexing."),
    SkillSpec("Redis", "Databases & Querying", ("redis", "caching"), learning_tip="Learn key expiration (TTL), cache-aside patterns, and rate limiting."),

    # Cloud, DevOps & Engineering
    SkillSpec("Git & GitHub", "Cloud & Engineering Tools", ("git", "github", "gitlab", "version control"), learning_tip="Practice branching, pull requests, resolving merge conflicts, and clean commits."),
    SkillSpec("Docker", "Cloud & Engineering Tools", ("docker", "containerization", "containers", "dockerfile"), siblings=("Kubernetes",), learning_tip="Write slim Dockerfiles, use .dockerignore, and run multi-service compose setups."),
    SkillSpec("Kubernetes", "Cloud & Engineering Tools", ("kubernetes", "k8s"), siblings=("Docker",), learning_tip="Learn pods, deployments, services, and basic health probes."),
    SkillSpec("AWS", "Cloud & Engineering Tools", ("aws", "amazon web services", "ec2", "s3", "lambda"), siblings=("Google Cloud (GCP)", "Microsoft Azure"), learning_tip="Practice S3 storage, IAM least-privilege roles, EC2/ECS, and Lambda basics."),
    SkillSpec("Google Cloud (GCP)", "Cloud & Engineering Tools", ("gcp", "google cloud", "google cloud platform"), siblings=("AWS", "Microsoft Azure"), learning_tip="Explore Cloud Run, Cloud Storage, and BigQuery fundamentals."),
    SkillSpec("Microsoft Azure", "Cloud & Engineering Tools", ("azure", "microsoft azure"), siblings=("AWS", "Google Cloud (GCP)"), learning_tip="Learn App Service, Blob Storage, and Azure SQL deployment basics."),
    SkillSpec("CI/CD", "Cloud & Engineering Tools", ("ci/cd", "cicd", "github actions", "jenkins", "continuous integration", "continuous deployment"), learning_tip="Automate linting and pytest runs on every pull request with GitHub Actions."),
    SkillSpec("Linux", "Cloud & Engineering Tools", ("linux", "bash", "shell scripting", "ubuntu"), learning_tip="Get comfortable with shell navigation, process inspection, permissions, and logs."),
    SkillSpec("Unit Testing", "Software Engineering", ("pytest", "unittest", "unit testing", "automated testing", "integration testing", "tdd"), learning_tip="Write deterministic unit tests with pytest covering normal and edge cases."),
    SkillSpec("Data Structures & Algorithms", "Software Engineering", ("data structures", "algorithms", "dsa", "problem solving", "leetcode"), learning_tip="Practice arrays, hash maps, trees, graphs, and time/space complexity analysis."),
    SkillSpec("Object-Oriented Programming", "Software Engineering", ("object-oriented programming", "object oriented programming", "oop", "oops"), learning_tip="Apply encapsulation, composition, and clean class interfaces in your projects."),
    SkillSpec("Agile & Collaboration", "Professional & Workflow", ("agile", "scrum", "jira", "team collaboration", "code review"), learning_tip="Describe sprint teamwork, code reviews, and stakeholder communication clearly."),
)

SKILL_BY_NAME: dict[str, SkillSpec] = {s.canonical: s for s in SKILL_TAXONOMY}


@dataclass(frozen=True)
class ExtractedSkill:
    """A canonical skill detected in a document along with its exact textual evidence."""

    canonical: str
    category: str
    matched_aliases: list[str]
    sections: list[str]
    evidence_snippets: list[str]
    mention_count: int


@dataclass(frozen=True)
class SkillGapItem:
    """Comparison status for a single skill requested in a job description."""

    canonical: str
    category: str
    status: str  # "matched" | "partial" | "missing"
    jd_importance: str  # "required" | "preferred" | "general"
    priority_score: float
    reason: str
    resume_evidence: list[str]
    jd_evidence: list[str]
    learning_tip: str


@dataclass
class SkillGapReport:
    """Complete breakdown of matched, partial, and missing skills with prioritized order."""

    matched: list[SkillGapItem]
    partial: list[SkillGapItem]
    missing: list[SkillGapItem]
    skill_score_pct: float
    learning_roadmap: list[SkillGapItem]


def _compile_alias_pattern(alias: str, case_sensitive: bool = False) -> re.Pattern[str]:
    """Compile a boundary-aware regex so short tokens never match inside unrelated words."""
    escaped = re.escape(alias)
    # Allow sentence-ending periods (e.g. "FastAPI.") while blocking dot-joined identifiers (e.g. "node.js")
    pattern = rf"(?<![A-Za-z0-9_+#.]){escaped}(?![A-Za-z0-9_+#]|\.[A-Za-z0-9])"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(pattern, flags)


_COMPILED_PATTERNS: dict[str, list[tuple[str, re.Pattern[str], bool]]] = {}
for _spec in SKILL_TAXONOMY:
    entries: list[tuple[str, re.Pattern[str], bool]] = []
    for _alias in _spec.aliases:
        entries.append((_alias, _compile_alias_pattern(_alias, case_sensitive=False), False))
    for _cs_alias in _spec.case_sensitive_aliases:
        entries.append((_cs_alias, _compile_alias_pattern(_cs_alias, case_sensitive=True), True))
    _COMPILED_PATTERNS[_spec.canonical] = entries


def _passes_context_guard(spec: SkillSpec, line: str, full_text_lower: str, section: str) -> bool:
    """Validate short/ambiguous tokens like C, R, Go, AI, ML, JS against local context."""
    if not spec.short_ambiguous:
        return True
    if section == "skills":
        return True
    line_low = line.lower()
    if any(hint in line_low for hint in spec.context_hints):
        return True
    # Also accept if the line looks like a comma/pipe-separated skill list
    if len(line.split()) <= 12 and ("," in line or "|" in line or "/" in line):
        return any(hint in full_text_lower for hint in spec.context_hints)
    return False


def extract_skills_from_sections(
    sections: dict[str, str],
    raw_text: str,
) -> dict[str, ExtractedSkill]:
    """Extract canonical skills with exact line evidence and section provenance."""
    source_sections = sections if sections else {"document": raw_text}
    full_text_lower = raw_text.lower()

    found_aliases: dict[str, set[str]] = {}
    found_sections: dict[str, set[str]] = {}
    found_snippets: dict[str, list[str]] = {}
    mention_counts: dict[str, int] = {}

    for sec_name, sec_text in source_sections.items():
        if not sec_text:
            continue
        for line in sec_text.splitlines():
            clean_line = line.strip()
            if not clean_line:
                continue
            for spec in SKILL_TAXONOMY:
                matched_here: list[str] = []
                line_hits = 0
                for alias, pattern, is_cs in _COMPILED_PATTERNS[spec.canonical]:
                    matches = pattern.findall(clean_line)
                    if not matches:
                        continue
                    # For case-sensitive short tokens, verify context
                    if is_cs or spec.short_ambiguous:
                        if not _passes_context_guard(spec, clean_line, full_text_lower, sec_name):
                            continue
                    matched_here.append(alias)
                    line_hits += len(matches)

                if matched_here:
                    cname = spec.canonical
                    found_aliases.setdefault(cname, set()).update(matched_here)
                    found_sections.setdefault(cname, set()).add(sec_name)
                    snippets = found_snippets.setdefault(cname, [])
                    if clean_line not in snippets and len(snippets) < 4:
                        snippets.append(clean_line[:220])
                    mention_counts[cname] = mention_counts.get(cname, 0) + line_hits

    results: dict[str, ExtractedSkill] = {}
    for spec in SKILL_TAXONOMY:
        cname = spec.canonical
        if cname in found_aliases:
            results[cname] = ExtractedSkill(
                canonical=cname,
                category=spec.category,
                matched_aliases=sorted(found_aliases[cname]),
                sections=sorted(found_sections[cname]),
                evidence_snippets=found_snippets[cname],
                mention_count=mention_counts[cname],
            )
    return results


def extract_jd_skills(
    mandatory_lines: list[str],
    preferred_lines: list[str],
    responsibility_lines: list[str],
    raw_jd_text: str,
) -> tuple[dict[str, ExtractedSkill], dict[str, str]]:
    """Extract canonical skills from JD and classify each as required, preferred, or general."""
    sections = {
        "required": "\n".join(mandatory_lines),
        "preferred": "\n".join(preferred_lines),
        "responsibility": "\n".join(responsibility_lines),
    }
    if not any(sections.values()):
        sections = {"general": raw_jd_text}

    skills = extract_skills_from_sections(sections, raw_jd_text)
    importance: dict[str, str] = {}
    for cname, skill in skills.items():
        if "required" in skill.sections or "responsibility" in skill.sections:
            importance[cname] = "required"
        elif "preferred" in skill.sections:
            importance[cname] = "preferred"
        else:
            importance[cname] = "required"
    return skills, importance


def build_skill_gap_report(
    resume_skills: dict[str, ExtractedSkill],
    jd_skills: dict[str, ExtractedSkill],
    jd_importance: dict[str, str],
    semantic_skill_scores: dict[str, tuple[float, str]] | None = None,
    semantic_partial_threshold: float = 0.45,
) -> SkillGapReport:
    """Classify JD skills into matched, partial, and missing with transparent priorities."""
    matched: list[SkillGapItem] = []
    partial: list[SkillGapItem] = []
    missing: list[SkillGapItem] = []

    weighted_earned = 0.0
    weighted_total = 0.0

    for cname, jd_skill in jd_skills.items():
        spec = SKILL_BY_NAME[cname]
        imp = jd_importance.get(cname, "required")
        imp_weight = 1.25 if imp == "required" else 0.75
        freq_bonus = min(0.3, 0.1 * max(0, jd_skill.mention_count - 1))
        priority_score = round((imp_weight + freq_bonus) * 10.0, 2)
        weighted_total += imp_weight

        if cname in resume_skills:
            res_skill = resume_skills[cname]
            in_experience_or_projects = any(
                s in {"experience", "projects", "other"} for s in res_skill.sections
            )
            if in_experience_or_projects or len(res_skill.sections) >= 1:
                weighted_earned += imp_weight
                matched.append(
                    SkillGapItem(
                        canonical=cname,
                        category=spec.category,
                        status="matched",
                        jd_importance=imp,
                        priority_score=priority_score,
                        reason=(
                            f"Found directly in your resume ({', '.join(res_skill.sections)}) "
                            f"via {', '.join(res_skill.matched_aliases)}."
                        ),
                        resume_evidence=res_skill.evidence_snippets,
                        jd_evidence=jd_skill.evidence_snippets,
                        learning_tip=spec.learning_tip,
                    )
                )
            continue

        # Check sibling skill overlap (e.g., Docker present when Kubernetes requested)
        present_siblings = [sib for sib in spec.siblings if sib in resume_skills]
        sem_sim, sem_chunk = (0.0, "")
        if semantic_skill_scores and cname in semantic_skill_scores:
            sem_sim, sem_chunk = semantic_skill_scores[cname]

        if present_siblings or sem_sim >= semantic_partial_threshold:
            weighted_earned += 0.5 * imp_weight
            if present_siblings:
                sib_evidence: list[str] = []
                for sib in present_siblings[:2]:
                    sib_evidence.extend(resume_skills[sib].evidence_snippets[:1])
                reason = (
                    f"Not explicitly named in your resume, but you have closely related skill(s): "
                    f"{', '.join(present_siblings)}."
                )
                evidence = sib_evidence
            else:
                reason = (
                    f"Not explicitly named in your resume, but your text shows related context "
                    f"(semantic similarity {sem_sim:.2f})."
                )
                evidence = [sem_chunk[:220]] if sem_chunk else []

            partial.append(
                SkillGapItem(
                    canonical=cname,
                    category=spec.category,
                    status="partial",
                    jd_importance=imp,
                    priority_score=priority_score,
                    reason=reason,
                    resume_evidence=evidence,
                    jd_evidence=jd_skill.evidence_snippets,
                    learning_tip=spec.learning_tip,
                )
            )
        else:
            missing.append(
                SkillGapItem(
                    canonical=cname,
                    category=spec.category,
                    status="missing",
                    jd_importance=imp,
                    priority_score=priority_score,
                    reason="No direct mention or closely related experience was found in your resume.",
                    resume_evidence=[],
                    jd_evidence=jd_skill.evidence_snippets,
                    learning_tip=spec.learning_tip,
                )
            )

    matched.sort(key=lambda x: (-x.priority_score, x.canonical))
    partial.sort(key=lambda x: (-x.priority_score, x.canonical))
    missing.sort(key=lambda x: (-x.priority_score, x.canonical))

    if weighted_total > 0:
        skill_score_pct = round((weighted_earned / weighted_total) * 100.0, 1)
    else:
        skill_score_pct = 0.0

    # Learning order: required missing first, then required partial, then preferred missing
    roadmap = sorted(
        [*missing, *partial],
        key=lambda x: (
            0 if x.status == "missing" else 1,
            0 if x.jd_importance == "required" else 1,
            -x.priority_score,
        ),
    )

    return SkillGapReport(
        matched=matched,
        partial=partial,
        missing=missing,
        skill_score_pct=skill_score_pct,
        learning_roadmap=roadmap,
    )
