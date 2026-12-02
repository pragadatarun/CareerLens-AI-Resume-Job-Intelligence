"""Grounded resume improvement analyzer and retrieval-based interview prep engine."""

from __future__ import annotations

import re
from dataclasses import dataclass

from core.matcher import MatchAnalysisResult
from core.parser import ParsedJobDescription, ParsedResume


@dataclass(frozen=True)
class ImprovementSuggestion:
    """An evidence-grounded resume improvement suggestion requiring user review."""

    suggestion_id: str
    category: str  # "Weak Action Verb" | "Missing Impact" | "Vague Wording" | "Repeated Verb" | "Section & Skill Clarity"
    section: str
    original_text: str
    suggested_improvement: str
    reason: str
    requires_user_review: bool = True


@dataclass(frozen=True)
class InterviewQuestion:
    """A tailored interview question with sample answer guidance."""

    question_id: str
    category: str  # "Technical" | "HR & Behavioral" | "Project-Based"
    difficulty: str  # "Beginner" | "Intermediate" | "Advanced"
    topic: str
    question: str
    why_asked: str
    sample_answer: str
    beginner_tip: str


_WEAK_VERB_MAP: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (
        re.compile(r"^(?:- )?(?:worked on|working on)\b", re.IGNORECASE),
        "Developed / Built / Implemented",
        "'Worked on' does not tell recruiters what your exact contribution was.",
    ),
    (
        re.compile(r"^(?:- )?(?:helped with|helped in|assisted with|assisted in)\b", re.IGNORECASE),
        "Collaborated on / Supported / Contributed to",
        "'Helped with' sounds passive; clarify the specific part you built or analyzed.",
    ),
    (
        re.compile(r"^(?:- )?(?:responsible for|duties included|tasked with)\b", re.IGNORECASE),
        "Led / Managed / Engineered",
        "'Responsible for' lists a duty instead of an action you took.",
    ),
    (
        re.compile(r"^(?:- )?(?:did|made|created)\b", re.IGNORECASE),
        "Designed / Built / Automated",
        "Using a more specific technical verb makes your achievement clearer.",
    ),
    (
        re.compile(r"^(?:- )?(?:handled|dealt with)\b", re.IGNORECASE),
        "Resolved / Streamlined / Maintained",
        "'Handled' is vague; describe how you improved or operated the system.",
    ),
)

_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?%|\b\d+\+?\b|\$\d+|\bms\b|\bseconds?\b|\bhours?\b", re.IGNORECASE)
_FIRST_WORD_RE = re.compile(r"^(?:- )?([A-Za-z]+)\b")


def analyze_resume_improvements(
    resume: ParsedResume,
    match_result: MatchAnalysisResult | None = None,
) -> list[ImprovementSuggestion]:
    """Inspect actual resume bullets and sections for grounded, truthful improvements.

    Never fabricates metrics, projects, or skills.
    """
    suggestions: list[ImprovementSuggestion] = []
    idx = 0

    target_sections = ("experience", "projects", "summary", "achievements")
    opening_verbs: dict[str, list[tuple[str, str]]] = {}

    for sec_name in target_sections:
        sec_text = resume.sections.get(sec_name, "")
        if not sec_text:
            continue

        for raw_line in sec_text.splitlines():
            line = raw_line.strip()
            if len(line) < 12:
                continue

            clean_body = line.lstrip("- ").strip()
            word_count = len(clean_body.split())

            # 1. Weak action verb check
            matched_weak = False
            for pattern, replacement_verbs, why in _WEAK_VERB_MAP:
                if pattern.match(line):
                    matched_weak = True
                    rewritten = pattern.sub(replacement_verbs.split(" / ")[0], clean_body, count=1)
                    idx += 1
                    suggestions.append(
                        ImprovementSuggestion(
                            suggestion_id=f"imp_{idx}",
                            category="Weak Action Verb",
                            section=sec_name,
                            original_text=clean_body,
                            suggested_improvement=(
                                f"{rewritten}  (Choose the verb that accurately reflects your role: {replacement_verbs}.)"
                            ),
                            reason=why,
                        )
                    )
                    break

            # 2. Missing measurable result in experience/project bullets
            if sec_name in {"experience", "projects"} and word_count >= 7 and not _METRIC_RE.search(clean_body):
                idx += 1
                suggestions.append(
                    ImprovementSuggestion(
                        suggestion_id=f"imp_{idx}",
                        category="Missing Impact",
                        section=sec_name,
                        original_text=clean_body,
                        suggested_improvement=(
                            f"{clean_body.rstrip('.')} — resulting in [add your real outcome, e.g., "
                            f"dataset size, response time, accuracy, or hours saved]."
                        ),
                        reason=(
                            "Recruiters look for concrete outcomes. Adding a real number you personally observed "
                            "(without guessing) makes this bullet much stronger."
                        ),
                    )
                )

            # 3. Overly brief / vague statement
            if not matched_weak and sec_name in {"experience", "projects", "summary"} and word_count < 6:
                idx += 1
                suggestions.append(
                    ImprovementSuggestion(
                        suggestion_id=f"imp_{idx}",
                        category="Vague Wording",
                        section=sec_name,
                        original_text=clean_body,
                        suggested_improvement=(
                            f"{clean_body} — [specify the tool/technology used and what problem it solved]."
                        ),
                        reason="This statement is very short; expanding what you built and which tools you used improves clarity.",
                    )
                )

            # Track opening verbs for repetition check
            if sec_name in {"experience", "projects"}:
                m_verb = _FIRST_WORD_RE.match(line)
                if m_verb:
                    verb = m_verb.group(1).lower()
                    if len(verb) >= 3:
                        opening_verbs.setdefault(verb, []).append((sec_name, clean_body))

    # 4. Repeated starting verbs
    for verb, occurrences in opening_verbs.items():
        if len(occurrences) >= 3:
            idx += 1
            sample_lines = " | ".join(line for _, line in occurrences[:3])
            suggestions.append(
                ImprovementSuggestion(
                    suggestion_id=f"imp_{idx}",
                    category="Repeated Verb",
                    section=occurrences[0][0],
                    original_text=f"Starts with '{verb}' {len(occurrences)} times: {sample_lines[:220]}",
                    suggested_improvement=(
                        f"Vary your opening verbs across bullets (e.g., Implemented, Engineered, Analyzed, Automated) "
                        f"instead of repeating '{verb}'."
                    ),
                    reason="Varied action verbs keep your resume engaging and distinguish design vs. execution work.",
                )
            )

    # 5. Structural section gaps
    if "skills" not in resume.sections:
        idx += 1
        suggestions.append(
            ImprovementSuggestion(
                suggestion_id=f"imp_{idx}",
                category="Section & Skill Clarity",
                section="skills",
                original_text="(No dedicated Skills section heading detected)",
                suggested_improvement=(
                    "Add a clear 'Technical Skills' section near the top grouping only the tools you actually know "
                    "(e.g., Languages, Frameworks, Databases, Tools)."
                ),
                reason="Both human reviewers and automated systems scan for a clear Skills section.",
            )
        )

    if "projects" not in resume.sections and "experience" not in resume.sections:
        idx += 1
        suggestions.append(
            ImprovementSuggestion(
                suggestion_id=f"imp_{idx}",
                category="Section & Skill Clarity",
                section="projects",
                original_text="(No Projects or Work Experience section heading detected)",
                suggested_improvement=(
                    "Add a 'Projects' or 'Work Experience' section with 2-4 bullet points describing what you built "
                    "and the tools you used."
                ),
                reason="Employers verify skills through concrete projects or internships, not just a skills list.",
            )
        )

    # 6. Grounded JD alignment reminder (if match result is available)
    if match_result is not None and match_result.skill_gap.partial:
        partial_names = ", ".join(item.canonical for item in match_result.skill_gap.partial[:4])
        idx += 1
        suggestions.append(
            ImprovementSuggestion(
                suggestion_id=f"imp_{idx}",
                category="Section & Skill Clarity",
                section="skills",
                original_text=f"Related experience detected, but exact terms not named: {partial_names}",
                suggested_improvement=(
                    f"If you have genuinely used {partial_names}, spell out the exact skill name in your Skills "
                    f"and Project bullets so recruiters and ATS filters find it immediately."
                ),
                reason="Resumes sometimes use informal phrasing while job posts search for standard skill names.",
            )
        )

    if match_result is not None and match_result.skill_gap.missing:
        missing_names = ", ".join(item.canonical for item in match_result.skill_gap.missing[:4])
        idx += 1
        suggestions.append(
            ImprovementSuggestion(
                suggestion_id=f"imp_{idx}",
                category="Section & Skill Clarity",
                section="learning_plan",
                original_text=f"Job asks for: {missing_names} (not found in your resume)",
                suggested_improvement=(
                    f"Do NOT add {missing_names} unless you truly know them. Instead, build a small real project "
                    f"with the top missing skill and then add it honestly."
                ),
                reason="Listing unverified skills hurts interview credibility; closing real gaps is safer and stronger.",
            )
        )

    return suggestions[:15]


# Curated local interview question bank (no paid generative APIs required)
_QUESTION_BANK: tuple[dict[str, object], ...] = (
    {
        "id": "qb_py_1",
        "category": "Technical",
        "difficulty": "Beginner",
        "topic": "Python",
        "tags": ("Python",),
        "question": "What is the difference between a list, a tuple, and a dictionary in Python, and when would you choose each?",
        "why_asked": "Tests foundational Python data structure fluency needed for writing clean, efficient code.",
        "sample_answer": "A list is mutable and ordered (good for dynamic collections). A tuple is immutable and ordered (good for fixed records or dictionary keys). A dictionary stores key-value pairs with O(1) average lookup time, ideal for fast mapping and counting.",
        "beginner_tip": "Give a quick 1-line real example for each (e.g., list of tasks, tuple of coordinates, dict mapping user ID to profile).",
    },
    {
        "id": "qb_py_2",
        "category": "Technical",
        "difficulty": "Intermediate",
        "topic": "Python",
        "tags": ("Python", "REST APIs"),
        "question": "How do Python virtual environments and exception handling help build reliable applications?",
        "why_asked": "Checks whether you understand dependency isolation and safe failure handling in real projects.",
        "sample_answer": "Virtual environments isolate project dependencies so package versions never conflict across projects. Specific try/except handling catches expected failures (like invalid file input or network timeouts) and returns clear error messages instead of crashing silently.",
        "beginner_tip": "Mention how you used venv and specific exceptions in one of your own projects.",
    },
    {
        "id": "qb_sql_1",
        "category": "Technical",
        "difficulty": "Beginner",
        "topic": "Structured Query Language (SQL)",
        "tags": ("Structured Query Language (SQL)", "PostgreSQL", "MySQL", "SQLite"),
        "question": "Explain the difference between INNER JOIN and LEFT JOIN, and why database indexes matter.",
        "why_asked": "SQL joins and indexing appear in nearly every software and data analyst interview.",
        "sample_answer": "INNER JOIN returns only rows that match in both tables, while LEFT JOIN returns all rows from the left table plus matching rows (or NULLs) from the right. Indexes speed up WHERE and JOIN lookups by avoiding full table scans, at a small cost to write speed and storage.",
        "beginner_tip": "Draw or talk through a tiny 2-table example such as Students and Submissions.",
    },
    {
        "id": "qb_ml_1",
        "category": "Technical",
        "difficulty": "Beginner",
        "topic": "Machine Learning",
        "tags": ("Machine Learning", "Scikit-learn"),
        "question": "Why do we split data into training, validation, and test sets, and what is overfitting?",
        "why_asked": "Verifies that you evaluate models honestly instead of memorizing training examples.",
        "sample_answer": "Training fits model parameters, validation tunes hyperparameters/thresholds, and the unseen test set measures real-world generalization. Overfitting happens when a model memorizes noise in training data, performing great on train data but poorly on new inputs.",
        "beginner_tip": "Connect this to how you measured accuracy or precision/recall on held-out data.",
    },
    {
        "id": "qb_nlp_1",
        "category": "Technical",
        "difficulty": "Intermediate",
        "topic": "Natural Language Processing",
        "tags": ("Natural Language Processing", "Sentence Transformers", "Hugging Face Transformers", "Large Language Models (LLMs)"),
        "question": "How do dense semantic embeddings (like Sentence-BERT) differ from TF-IDF keyword matching?",
        "why_asked": "Tests whether you understand meaning-based retrieval vs. exact word counting.",
        "sample_answer": "TF-IDF represents text as sparse word-frequency vectors, so synonyms like 'REST API' and 'backend web service' do not overlap directly. Sentence-BERT encodes whole sentences into dense 384-dimensional vectors where semantically similar meanings lie close together in cosine space.",
        "beginner_tip": "Explain when TF-IDF is still useful (exact skill keywords, ultra-fast baseline comparison).",
    },
    {
        "id": "qb_dl_1",
        "category": "Technical",
        "difficulty": "Advanced",
        "topic": "Deep Learning",
        "tags": ("Deep Learning", "PyTorch", "TensorFlow"),
        "question": "How would you optimize a PyTorch/Transformer inference pipeline so it stays responsive on a CPU-only laptop?",
        "why_asked": "Demonstrates practical ML engineering awareness beyond just training notebooks.",
        "sample_answer": "Load the model once as a singleton in eval mode, disable gradient tracking, batch multiple texts together instead of one-by-one loops, tune CPU thread counts, normalize embeddings once for fast dot-product similarity, and cache embeddings by content hash.",
        "beginner_tip": "Highlight caching unchanged inputs and measuring stage latencies with a profiler.",
    },
    {
        "id": "qb_api_1",
        "category": "Technical",
        "difficulty": "Intermediate",
        "topic": "Backend & APIs",
        "tags": ("FastAPI", "Flask", "Django", "Node.js", "REST APIs", "Spring Boot"),
        "question": "What makes a REST API well-designed (HTTP methods, status codes, validation, and error responses)?",
        "why_asked": "Evaluates practical backend engineering habits.",
        "sample_answer": "Use clear resource nouns and appropriate HTTP verbs (GET/POST/PUT/DELETE), return accurate status codes (200, 201, 400, 404, 500), validate inputs at the boundary, and return consistent structured JSON errors without leaking stack traces.",
        "beginner_tip": "Walk through one endpoint you built and explain how it handles bad input.",
    },
    {
        "id": "qb_web_1",
        "category": "Technical",
        "difficulty": "Intermediate",
        "topic": "Frontend & Web",
        "tags": ("React", "JavaScript", "TypeScript", "HTML & CSS", "Streamlit"),
        "question": "How do you manage state cleanly and avoid unnecessary re-renders or slow UI updates in web apps?",
        "why_asked": "Checks if you think about responsiveness and user experience.",
        "sample_answer": "Keep state minimal and localized to components that need it, cache expensive fetches/computations, debounce or batch user submissions via forms, and show clear loading feedback during async work.",
        "beginner_tip": "Mention specific techniques like React hooks/memoization or Streamlit caching & fragments.",
    },
    {
        "id": "qb_data_1",
        "category": "Technical",
        "difficulty": "Intermediate",
        "topic": "Data Analysis",
        "tags": ("Pandas", "NumPy", "Data Analysis", "Data Visualization", "Power BI", "Tableau", "Microsoft Excel"),
        "question": "When given a messy real-world dataset, what steps do you follow before building charts or models?",
        "why_asked": "Tests real analytical rigor rather than jumping straight to pretty charts.",
        "sample_answer": "Inspect row counts, schema types, missing values, duplicates, and outliers; understand business definitions; clean and document assumptions; and validate summary totals before visualizing.",
        "beginner_tip": "Share one specific data-cleaning issue you caught in a college or internship dataset.",
    },
    {
        "id": "qb_devops_1",
        "category": "Technical",
        "difficulty": "Intermediate",
        "topic": "Docker & CI/CD",
        "tags": ("Docker", "Kubernetes", "CI/CD", "AWS", "Linux", "Git & GitHub"),
        "question": "Why do teams use Docker containers and CI/CD pipelines even for small applications?",
        "why_asked": "Assesses engineering maturity and deployment readiness.",
        "sample_answer": "Docker packages exact OS, Python, and library versions so 'works on my machine' bugs disappear. CI/CD automatically runs tests and checks on every push, catching regressions before code is merged or deployed.",
        "beginner_tip": "Even if you haven't used Kubernetes in production, explain GitHub Actions + pytest or basic Dockerfiles.",
    },
    {
        "id": "qb_dsa_1",
        "category": "Technical",
        "difficulty": "Beginner",
        "topic": "Data Structures & Algorithms",
        "tags": ("Data Structures & Algorithms", "Object-Oriented Programming", "Java", "C++", "C"),
        "question": "How do you choose between an array/list and a hash map when optimizing a slow search problem?",
        "why_asked": "Core computer science problem-solving check for freshers and SDE interviews.",
        "sample_answer": "Linear scans in an unsorted array take O(n) per lookup, which becomes O(n^2) inside nested loops. Trading extra O(n) memory for a hash map/set drops lookups to O(1) average time, bringing total time to O(n).",
        "beginner_tip": "Always state time and space complexity clearly before coding.",
    },
    {
        "id": "qb_test_1",
        "category": "Technical",
        "difficulty": "Intermediate",
        "topic": "Testing & Quality",
        "tags": ("Unit Testing", "Git & GitHub"),
        "question": "What is the difference between unit testing and integration testing, and what edge cases should you always test?",
        "why_asked": "Checks whether you write maintainable, verified software.",
        "sample_answer": "Unit tests verify individual functions in isolation, while integration tests verify how modules work together end-to-end. Always test empty inputs, malformed files, boundary thresholds, and error paths—not just the happy path.",
        "beginner_tip": "Mention running pytest locally before committing changes.",
    },
    {
        "id": "qb_hr_1",
        "category": "HR & Behavioral",
        "difficulty": "Beginner",
        "topic": "Introduction",
        "tags": (),
        "question": "Tell me about yourself and why you are interested in this role.",
        "why_asked": "Sets the tone of the interview and checks communication clarity and genuine motivation.",
        "sample_answer": "Use the Present-Past-Future structure: summarize your current degree/role and key strengths, highlight 1-2 relevant projects or internships with outcomes, and connect them directly to what this job requires.",
        "beginner_tip": "Keep your answer concise (60-90 seconds) and focus on skills relevant to this job description.",
    },
    {
        "id": "qb_hr_2",
        "category": "HR & Behavioral",
        "difficulty": "Intermediate",
        "topic": "Problem Solving & Teamwork",
        "tags": ("Agile & Collaboration",),
        "question": "Describe a time you faced a difficult bug or tight deadline in a project. How did you handle it?",
        "why_asked": "Evaluates resilience, debugging habits, and teamwork under pressure.",
        "sample_answer": "Answer using STAR (Situation, Task, Action, Result): state the project context, what broke, the systematic steps you took to isolate and fix it, and what you learned or prevented going forward.",
        "beginner_tip": "Never blame teammates—focus on what *you* investigated, communicated, and resolved.",
    },
    {
        "id": "qb_hr_3",
        "category": "HR & Behavioral",
        "difficulty": "Beginner",
        "topic": "Skill Gaps & Learning",
        "tags": (),
        "question": "What do you do when a job or project requires a tool you haven't used before?",
        "why_asked": "For freshers and career switchers, learning speed matters more than knowing every tool upfront.",
        "sample_answer": "I break the tool down into fundamentals, read the official docs, build a small working example to test core concepts, and map it to tools I already know (for example, learning FastAPI quickly after using Flask, or PostgreSQL after SQLite).",
        "beginner_tip": "Be honest about what you know today while showing concrete steps you're taking to learn gaps.",
    },
)


def generate_interview_prep(
    *,
    resume: ParsedResume | None = None,
    jd: ParsedJobDescription | None = None,
    match_result: MatchAnalysisResult | None = None,
    model=None,
) -> tuple[list[InterviewQuestion], str]:
    """Generate tailored Technical, HR, and Project-Based interview questions.

    Uses Sentence-BERT semantic retrieval when `model` + `jd` are available,
    falling back cleanly to skill-tag + keyword matching without paid APIs.
    """
    relevant_skills: set[str] = set()
    gap_skills: set[str] = set()

    if match_result is not None:
        relevant_skills.update(match_result.jd_skills.keys())
        relevant_skills.update(match_result.resume_skills.keys())
        gap_skills.update(item.canonical for item in match_result.skill_gap.missing[:5])
        gap_skills.update(item.canonical for item in match_result.skill_gap.partial[:5])

    scored_entries: list[tuple[float, dict[str, object]]] = []

    retrieval_mode = "skill_and_keyword"
    semantic_scores: list[float] | None = None
    if model is not None and jd is not None:
        try:
            from core.embeddings import cosine_similarity_matrix, encode_texts

            jd_context = f"{jd.job_title}. " + " ".join(r.text for r in jd.requirements[:8])
            q_texts = [f"{e['topic']}: {e['question']}" for e in _QUESTION_BANK]
            vecs, _, _ = encode_texts([jd_context, *q_texts], model=model, use_cache=True)
            sims = cosine_similarity_matrix(vecs[0:1], vecs[1:])[0]
            semantic_scores = [float(s) for s in sims]
            retrieval_mode = "semantic_sbert_and_skills"
        except Exception:
            semantic_scores = None

    jd_text_low = jd.raw_text.lower() if jd is not None else ""
    for i, entry in enumerate(_QUESTION_BANK):
        tags = set(entry["tags"])  # type: ignore[arg-type]
        score = 0.0
        if tags & relevant_skills:
            score += 2.0 + 0.5 * len(tags & relevant_skills)
        if tags & gap_skills:
            score += 1.2
        if entry["category"] == "HR & Behavioral":
            score += 1.5
        if jd_text_low and any(t.lower() in jd_text_low for t in tags):
            score += 1.0
        if semantic_scores is not None:
            score += max(0.0, semantic_scores[i]) * 3.0
        scored_entries.append((score, entry))

    scored_entries.sort(key=lambda item: -item[0])

    questions: list[InterviewQuestion] = []
    # Pick top 6 Technical + 3 HR from bank
    tech_count = 0
    hr_count = 0
    for _, entry in scored_entries:
        cat = str(entry["category"])
        if cat == "Technical" and tech_count < 6:
            tech_count += 1
        elif cat == "HR & Behavioral" and hr_count < 3:
            hr_count += 1
        else:
            continue

        topic = str(entry["topic"])
        if topic in gap_skills:
            why_extra = f" (Priority area: '{topic}' appeared in the job description as a gap to strengthen.)"
        else:
            why_extra = ""

        questions.append(
            InterviewQuestion(
                question_id=str(entry["id"]),
                category=cat,
                difficulty=str(entry["difficulty"]),
                topic=topic,
                question=str(entry["question"]),
                why_asked=str(entry["why_asked"]) + why_extra,
                sample_answer=str(entry["sample_answer"]),
                beginner_tip=str(entry["beginner_tip"]),
            )
        )

    # Generate grounded Project-Based questions directly from actual resume lines
    project_lines: list[str] = []
    if resume is not None:
        for sec in ("projects", "experience"):
            sec_text = resume.sections.get(sec, "")
            for ln in sec_text.splitlines():
                clean_ln = ln.lstrip("- ").strip()
                if len(clean_ln.split()) >= 6 and clean_ln not in project_lines:
                    project_lines.append(clean_ln)

    target_role = jd.job_title if jd is not None else "your target role"
    for p_idx, proj_snippet in enumerate(project_lines[:3], start=1):
        difficulty = "Intermediate" if p_idx <= 2 else "Advanced"
        questions.append(
            InterviewQuestion(
                question_id=f"proj_{p_idx}",
                category="Project-Based",
                difficulty=difficulty,
                topic="Your Resume Project / Experience",
                question=(
                    f"Walk me through this item from your resume: \"{proj_snippet[:160]}\" — "
                    f"what problem did it solve, what trade-offs did you make, and how does it prepare you for {target_role}?"
                ),
                why_asked="Interviewers almost always pick specific lines from your Projects/Experience to verify real ownership.",
                sample_answer=(
                    "Structure your explanation in 4 parts: (1) Goal & users, (2) Tools/architecture you personally built, "
                    "(3) One challenge or bug you solved, and (4) Concrete outcome plus what you'd improve next."
                ),
                beginner_tip="Practice explaining this project clearly in under 2 minutes without reading off your resume.",
            )
        )

    if not project_lines:
        questions.append(
            InterviewQuestion(
                question_id="proj_fallback",
                category="Project-Based",
                difficulty="Beginner",
                topic="Academic / Capstone Project",
                question=f"Describe your strongest technical project and explain how the skills you used apply to {target_role}.",
                why_asked="Even without prior industry work, interviewers evaluate how you build and debug real projects.",
                sample_answer=(
                    "Explain why you chose the project, your exact technical stack, how you tested it, and one measurable "
                    "result or lesson learned."
                ),
                beginner_tip="Upload your resume on the Resume Analyzer page to get questions tied to your exact projects.",
            )
        )

    # Gap-focused bridge question if missing skills exist
    if match_result is not None and match_result.skill_gap.missing:
        top_gap = match_result.skill_gap.missing[0]
        questions.append(
            InterviewQuestion(
                question_id="gap_bridge_1",
                category="Technical",
                difficulty="Intermediate",
                topic=f"Gap Prep: {top_gap.canonical}",
                question=(
                    f"This job lists {top_gap.canonical}, which isn't prominent on your resume yet. "
                    f"How would you explain your understanding of {top_gap.canonical} and how quickly you can ramp up?"
                ),
                why_asked="Helps you handle gap questions honestly instead of getting caught off guard.",
                sample_answer=(
                    f"Be transparent about your current level, connect {top_gap.canonical} to related skills you already have, "
                    f"and mention concrete practice steps: {top_gap.learning_tip}"
                ),
                beginner_tip="Honesty + a clear learning plan builds much more trust than guessing.",
            )
        )

    return questions, retrieval_mode
