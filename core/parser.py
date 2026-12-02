"""Document parsing, section detection, chunking, and JD structuring for CareerLens."""

from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

from core.config import (
    CHUNK_OVERLAP_WORDS,
    MAX_CHUNK_WORDS,
    MAX_UPLOAD_SIZE_MB,
    MIN_CHARS_PER_PAGE,
    MIN_CHUNK_CHARS,
    MIN_PDF_TEXT_CHARS,
)


class DocumentParseError(ValueError):
    """Raised when an uploaded file or pasted text cannot be safely parsed."""


@dataclass(frozen=True)
class TextChunk:
    """A bounded semantic chunk tied back to its source resume section."""

    chunk_id: str
    section: str
    text: str
    word_count: int


@dataclass(frozen=True)
class ContactSummary:
    """Lightweight contact completeness check (presence & masked preview only)."""

    has_email: bool
    has_phone: bool
    has_linkedin: bool
    has_github: bool
    detected_items: list[str] = field(default_factory=list)


@dataclass
class ParsedResume:
    """Structured output of resume text extraction and sectioning."""

    filename: str
    file_type: str
    raw_text: str
    content_hash: str
    page_count: int
    char_count: int
    word_count: int
    needs_ocr: bool
    ocr_reason: str
    sections: dict[str, str]
    chunks: list[TextChunk]
    contact_summary: ContactSummary


@dataclass(frozen=True)
class RequirementItem:
    """A single structured requirement extracted from a job description."""

    req_id: str
    text: str
    category: str  # "required" | "preferred" | "responsibility"
    weight: float


@dataclass
class ParsedJobDescription:
    """Structured representation of a target job description."""

    job_title: str
    raw_text: str
    content_hash: str
    word_count: int
    mandatory_requirements: list[str]
    preferred_requirements: list[str]
    responsibilities: list[str]
    qualifications: list[str]
    experience_requirements: list[str]
    requirements: list[RequirementItem]


_SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "summary",
        re.compile(
            r"^(?:professional\s+summary|career\s+summary|summary|profile|about\s+me|objective|career\s+objective)$",
            re.IGNORECASE,
        ),
    ),
    (
        "skills",
        re.compile(
            r"^(?:technical\s+skills|core\s+skills|key\s+skills|skills|skills\s*&\s*tools|technologies|tech\s+stack|competencies|tools\s+and\s+technologies)$",
            re.IGNORECASE,
        ),
    ),
    (
        "experience",
        re.compile(
            r"^(?:work\s+experience|professional\s+experience|experience|employment\s+history|internships?|career\s+history|relevant\s+experience)$",
            re.IGNORECASE,
        ),
    ),
    (
        "projects",
        re.compile(
            r"^(?:projects?|academic\s+projects|personal\s+projects|key\s+projects|selected\s+projects|open\s+source)$",
            re.IGNORECASE,
        ),
    ),
    (
        "education",
        re.compile(
            r"^(?:education|academic\s+background|academic\s+qualifications|qualifications|degrees?)$",
            re.IGNORECASE,
        ),
    ),
    (
        "certifications",
        re.compile(
            r"^(?:certifications?|licenses?\s*(?:and|&)\s*certifications?|courses|training)$",
            re.IGNORECASE,
        ),
    ),
    (
        "achievements",
        re.compile(
            r"^(?:achievements?|awards?|honors?|accomplishments?|publications?|extracurriculars?)$",
            re.IGNORECASE,
        ),
    ),
    (
        "contact",
        re.compile(r"^(?:contact|contact\s+information|personal\s+details)$", re.IGNORECASE),
    ),
]

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,4}\)?[\s.-]?){2}\d{3,4}")
_LINKEDIN_RE = re.compile(r"linkedin\.com/in/[A-Za-z0-9_-]+", re.IGNORECASE)
_GITHUB_RE = re.compile(r"github\.com/[A-Za-z0-9_-]+", re.IGNORECASE)

_JD_BOILERPLATE_RE = re.compile(
    r"^(?:equal\s+opportunity|we\s+are\s+an\s+equal|benefits\s+include|what\s+we\s+offer|"
    r"about\s+the\s+company|company\s+overview|how\s+to\s+apply|salary\s+range|"
    r"compensation\s+and\s+benefits)\b",
    re.IGNORECASE,
)

_EXP_LINE_RE = re.compile(
    r"\b(?:\d+\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience|freshers?\s+(?:welcome|can\s+apply)|"
    r"entry[- ]level|new\s+grad|intern(?:ship)?)\b",
    re.IGNORECASE,
)

_QUAL_LINE_RE = re.compile(
    r"\b(?:b\.?tech|b\.?e\.?|b\.?sc|m\.?tech|m\.?sc|bachelor(?:'s)?|master(?:'s)?|phd|"
    r"degree\s+in|computer\s+science|engineering|equivalent\s+experience|certification)\b",
    re.IGNORECASE,
)


def compute_text_hash(text: str) -> str:
    """Return a deterministic SHA-256 hash of whitespace-normalized text."""
    normalized = re.sub(r"\s+", " ", text.strip())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def clean_extracted_text(text: str) -> str:
    """Normalize line breaks, bullet characters, and redundant spaces while preserving structure."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    text = re.sub(r"[\u2022\u25cf\u25aa\u25e6\uf0b7]", "- ", text)
    lines: list[str] = []
    for raw_line in text.splitlines():
        cleaned = re.sub(r"[ \t]+", " ", raw_line).strip()
        if cleaned:
            lines.append(cleaned)
        elif lines and lines[-1] != "":
            lines.append("")
    return "\n".join(lines).strip()


def _extract_pdf(file_bytes: bytes) -> tuple[str, int, int]:
    """Extract text from PDF bytes using PyMuPDF and count embedded images."""
    try:
        import pymupdf as fitz  # PyMuPDF
    except ImportError as exc:
        raise DocumentParseError(
            "PDF reading library (PyMuPDF) is not installed in this environment."
        ) from exc

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise DocumentParseError(
            "This PDF file appears damaged or encrypted and could not be opened. "
            "Please export a fresh PDF or upload a DOCX/TXT version."
        ) from exc

    page_count = len(doc)
    if page_count == 0:
        doc.close()
        raise DocumentParseError("This PDF contains zero pages.")

    pages_text: list[str] = []
    image_count = 0
    try:
        for page in doc:
            pages_text.append(page.get_text("text"))
            image_count += len(page.get_images(full=False))
    finally:
        doc.close()

    return "\n".join(pages_text), page_count, image_count


def _extract_docx(file_bytes: bytes) -> str:
    """Extract text from DOCX paragraphs and tables in true document reading order."""
    try:
        from docx import Document
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError as exc:
        raise DocumentParseError(
            "DOCX reading library (python-docx) is not installed in this environment."
        ) from exc

    try:
        doc = Document(io.BytesIO(file_bytes))
    except Exception as exc:
        raise DocumentParseError(
            "This DOCX file appears corrupted or invalid. Please re-save it as .docx or .pdf."
        ) from exc

    parts: list[str] = []
    for child in doc.element.body.iterchildren():
        if isinstance(child, CT_P):
            txt = Paragraph(child, doc).text.strip()
            if txt:
                parts.append(txt)
        elif isinstance(child, CT_Tbl):
            table = Table(child, doc)
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    deduped = list(dict.fromkeys(row_cells))
                    parts.append(" | ".join(deduped))

    return "\n".join(parts)


def _extract_txt(file_bytes: bytes) -> str:
    """Decode plain-text bytes safely with UTF-8 and Latin-1 fallback."""
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentParseError("Could not decode this text file. Please save it as UTF-8 .txt.")


def detect_contact_summary(text: str) -> ContactSummary:
    """Check presence of contact channels without storing raw personal identifiers."""
    has_email = bool(_EMAIL_RE.search(text))
    has_phone = bool(_PHONE_RE.search(text))
    has_linkedin = bool(_LINKEDIN_RE.search(text))
    has_github = bool(_GITHUB_RE.search(text))

    items: list[str] = []
    if has_email:
        items.append("Email address detected")
    if has_phone:
        items.append("Phone number detected")
    if has_linkedin:
        items.append("LinkedIn profile link detected")
    if has_github:
        items.append("GitHub profile link detected")

    return ContactSummary(
        has_email=has_email,
        has_phone=has_phone,
        has_linkedin=has_linkedin,
        has_github=has_github,
        detected_items=items,
    )


def _match_section_heading(line: str) -> str | None:
    """Return canonical section name if a short line looks like a resume heading."""
    candidate = re.sub(r"[:|\-–—•*#]+$", "", line.strip()).strip()
    if not candidate or len(candidate) > 48 or len(candidate.split()) > 5:
        return None
    for section_name, pattern in _SECTION_PATTERNS:
        if pattern.match(candidate):
            return section_name
    return None


def detect_resume_sections(text: str) -> dict[str, str]:
    """Segment resume text into canonical sections while preserving top contact block."""
    sections: dict[str, list[str]] = {
        "contact": [],
        "summary": [],
        "skills": [],
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
        "achievements": [],
        "other": [],
    }

    current_section = "contact"
    seen_named_section = False

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        matched_heading = _match_section_heading(stripped)
        if matched_heading:
            current_section = matched_heading
            seen_named_section = True
            continue

        # Once past the top ~8 lines without a heading, route general lines to "other"
        if current_section == "contact" and not seen_named_section and len(sections["contact"]) >= 8:
            current_section = "other"

        sections[current_section].append(stripped)

    return {k: "\n".join(v).strip() for k, v in sections.items() if v}


def chunk_resume_sections(
    sections: dict[str, str],
    raw_text: str,
    max_words: int = MAX_CHUNK_WORDS,
    overlap_words: int = CHUNK_OVERLAP_WORDS,
) -> list[TextChunk]:
    """Split resume sections into fine-grained bullet/line chunks capped at max_words.

    Keeping individual bullets/lines separate avoids diluting MiniLM cosine similarity
    across unrelated topics and produces pinpoint evidence snippets.
    """
    chunks: list[TextChunk] = []
    source_items = list(sections.items()) if sections else [("full_resume", raw_text)]

    idx = 0
    for section, content in source_items:
        if not content or len(content.strip()) < MIN_CHUNK_CHARS:
            continue

        lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
        short_buffer: list[str] = []

        def _flush_short() -> None:
            nonlocal idx
            if not short_buffer:
                return
            joined = " ".join(short_buffer).strip()
            if len(joined) >= MIN_CHUNK_CHARS:
                idx += 1
                chunks.append(TextChunk(f"chunk_{idx}", section, joined, len(joined.split())))
            short_buffer.clear()

        for line in lines:
            clean_ln = line.lstrip("- ").strip()
            words = clean_ln.split()
            if not words:
                continue

            # Substantive bullets/statements become their own crisp semantic unit
            if len(words) >= 6 and len(words) <= max_words:
                _flush_short()
                if len(clean_ln) >= MIN_CHUNK_CHARS:
                    idx += 1
                    chunks.append(TextChunk(f"chunk_{idx}", section, clean_ln, len(words)))
                continue

            if len(words) > max_words:
                _flush_short()
                step = max(1, max_words - overlap_words)
                for start in range(0, len(words), step):
                    window = words[start : start + max_words]
                    chunk_text = " ".join(window)
                    if len(chunk_text) >= MIN_CHUNK_CHARS:
                        idx += 1
                        chunks.append(TextChunk(f"chunk_{idx}", section, chunk_text, len(window)))
                    if start + max_words >= len(words):
                        break
                continue

            # Combine tiny lines (e.g., degree line or short skill lines) up to max_words
            if len(short_buffer) + len(words) > max_words:
                _flush_short()
            short_buffer.extend(words)

        _flush_short()

    if not chunks and raw_text.strip():
        words = raw_text.strip().split()
        chunks.append(TextChunk("chunk_1", "full_resume", raw_text.strip(), len(words)))

    return chunks


def parse_resume_bytes(file_bytes: bytes, filename: str) -> ParsedResume:
    """Parse an uploaded PDF, DOCX, or TXT resume into structured sections and chunks."""
    if not file_bytes:
        raise DocumentParseError("The uploaded file is empty. Please upload a valid resume file.")

    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_SIZE_MB:
        raise DocumentParseError(
            f"This file is {size_mb:.1f} MB, which exceeds the {MAX_UPLOAD_SIZE_MB} MB limit."
        )

    ext = Path(filename).suffix.lower()
    if ext not in {".pdf", ".docx", ".txt"}:
        raise DocumentParseError(
            f"Unsupported file format '{ext or 'unknown'}'. Please upload a PDF, DOCX, or TXT resume."
        )

    page_count = 1
    image_count = 0
    if ext == ".pdf":
        raw, page_count, image_count = _extract_pdf(file_bytes)
    elif ext == ".docx":
        raw = _extract_docx(file_bytes)
    else:
        raw = _extract_txt(file_bytes)

    cleaned = clean_extracted_text(raw)
    char_count = len(cleaned)
    word_count = len(cleaned.split()) if cleaned else 0

    needs_ocr = False
    ocr_reason = ""
    if ext == ".pdf":
        chars_per_page = char_count / max(1, page_count)
        if char_count < MIN_PDF_TEXT_CHARS or (chars_per_page < MIN_CHARS_PER_PAGE and image_count > 0):
            needs_ocr = True
            ocr_reason = (
                f"Only {char_count} readable characters were found across {page_count} PDF page(s)"
                + (f" ({image_count} embedded image(s) detected)" if image_count else "")
                + ". This usually means the PDF was saved as a scanned image rather than selectable text. "
                "OCR (Optical Character Recognition) or re-exporting from Word/Google Docs as a text PDF or DOCX is required."
            )

    if not cleaned and not needs_ocr:
        raise DocumentParseError(
            "No readable text was found in this document. Please check the file or paste your resume text."
        )

    sections = detect_resume_sections(cleaned) if cleaned else {}
    chunks = chunk_resume_sections(sections, cleaned) if cleaned else []
    contact = detect_contact_summary(cleaned) if cleaned else ContactSummary(False, False, False, False)

    return ParsedResume(
        filename=filename,
        file_type=ext.lstrip(".").upper(),
        raw_text=cleaned,
        content_hash=compute_text_hash(cleaned or filename),
        page_count=page_count,
        char_count=char_count,
        word_count=word_count,
        needs_ocr=needs_ocr,
        ocr_reason=ocr_reason,
        sections=sections,
        chunks=chunks,
        contact_summary=contact,
    )


def parse_resume_text(text: str, label: str = "pasted_resume.txt") -> ParsedResume:
    """Parse plain resume text directly (used for sample data and paste mode)."""
    cleaned = clean_extracted_text(text)
    if not cleaned or len(cleaned) < 20:
        raise DocumentParseError(
            "Please provide at least a few lines of resume text so CareerLens can analyze it."
        )
    sections = detect_resume_sections(cleaned)
    chunks = chunk_resume_sections(sections, cleaned)
    contact = detect_contact_summary(cleaned)
    return ParsedResume(
        filename=label,
        file_type="TEXT",
        raw_text=cleaned,
        content_hash=compute_text_hash(cleaned),
        page_count=1,
        char_count=len(cleaned),
        word_count=len(cleaned.split()),
        needs_ocr=False,
        ocr_reason="",
        sections=sections,
        chunks=chunks,
        contact_summary=contact,
    )


def _extract_job_title(lines: list[str]) -> str:
    """Infer the target job title from explicit labels or opening line."""
    for line in lines[:6]:
        explicit = re.match(r"^(?:job\s+title|role|position)\s*[:\-]\s*(.+)$", line, re.IGNORECASE)
        if explicit:
            return explicit.group(1).strip()[:100]

    for line in lines[:4]:
        candidate = line.lstrip("-* ").strip()
        if 3 <= len(candidate) <= 85 and not candidate.endswith("."):
            if not re.match(r"^(?:about|overview|summary|responsibilities|requirements)\b", candidate, re.I):
                return candidate
    return "Target Role"


def parse_job_description(jd_text: str) -> ParsedJobDescription:
    """Structure a pasted or uploaded job description into categorized requirements."""
    cleaned = clean_extracted_text(jd_text)
    if not cleaned or len(cleaned) < 30:
        raise DocumentParseError(
            "The job description is too short to analyze. Please paste the full job post or use a sample."
        )

    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    job_title = _extract_job_title(lines)

    mandatory: list[str] = []
    preferred: list[str] = []
    responsibilities: list[str] = []
    qualifications: list[str] = []
    experience_reqs: list[str] = []

    current_bucket = "required"
    skip_boilerplate = False

    for line in lines:
        stripped = re.sub(r"^[-*•\d.)]+\s*", "", line).strip()
        if not stripped:
            continue

        # Detect section headers inside JD
        low = stripped.lower().rstrip(":")
        if len(stripped.split()) <= 6:
            if _JD_BOILERPLATE_RE.match(low):
                skip_boilerplate = True
                continue
            if any(k in low for k in ("preferred", "nice to have", "bonus", "good to have", "optional")):
                current_bucket = "preferred"
                skip_boilerplate = False
                continue
            if any(k in low for k in ("responsibilities", "what you will do", "what you'll do", "duties", "key tasks")):
                current_bucket = "responsibility"
                skip_boilerplate = False
                continue
            if any(
                k in low
                for k in (
                    "requirements",
                    "required skills",
                    "must have",
                    "qualifications",
                    "who you are",
                    "skills needed",
                    "technical skills",
                    "what we look for",
                )
            ):
                current_bucket = "required"
                skip_boilerplate = False
                continue

        if skip_boilerplate or len(stripped) < 12:
            continue

        # Inline overrides for lines explicitly labeled preferred/bonus or mandatory
        line_bucket = current_bucket
        if re.search(r"\b(?:preferred|nice to have|bonus|plus|desirable|optional)\b", stripped, re.IGNORECASE):
            line_bucket = "preferred"
        elif re.search(r"\b(?:must have|mandatory|required|essential|minimum)\b", stripped, re.IGNORECASE):
            line_bucket = "required"

        if _EXP_LINE_RE.search(stripped) and stripped not in experience_reqs:
            experience_reqs.append(stripped)
        if _QUAL_LINE_RE.search(stripped) and stripped not in qualifications:
            qualifications.append(stripped)

        if line_bucket == "preferred":
            if stripped not in preferred:
                preferred.append(stripped)
        elif line_bucket == "responsibility":
            if stripped not in responsibilities:
                responsibilities.append(stripped)
        else:
            if stripped not in mandatory:
                mandatory.append(stripped)

    # Ensure we always have requirement items even for unstructured paragraph JDs
    requirements: list[RequirementItem] = []
    req_idx = 0
    for item in mandatory:
        req_idx += 1
        requirements.append(RequirementItem(f"req_{req_idx}", item, "required", 1.2))
    for item in responsibilities:
        req_idx += 1
        requirements.append(RequirementItem(f"req_{req_idx}", item, "responsibility", 1.0))
    for item in preferred:
        req_idx += 1
        requirements.append(RequirementItem(f"req_{req_idx}", item, "preferred", 0.7))

    if not requirements:
        # Sentence split fallback for unformatted prose JDs
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if len(s.strip()) >= 20]
        for sent in sentences[:15]:
            req_idx += 1
            mandatory.append(sent)
            requirements.append(RequirementItem(f"req_{req_idx}", sent, "required", 1.0))

    return ParsedJobDescription(
        job_title=job_title,
        raw_text=cleaned,
        content_hash=compute_text_hash(cleaned),
        word_count=len(cleaned.split()),
        mandatory_requirements=mandatory,
        preferred_requirements=preferred,
        responsibilities=responsibilities,
        qualifications=qualifications,
        experience_requirements=experience_reqs,
        requirements=requirements,
    )
