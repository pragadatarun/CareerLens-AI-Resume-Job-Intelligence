"""Unit tests for document parsing, section detection, chunking, and JD extraction."""

from __future__ import annotations

import io
import pytest

from core.parser import (
    DocumentParseError,
    chunk_resume_sections,
    detect_resume_sections,
    parse_job_description,
    parse_resume_bytes,
    parse_resume_text,
)


def test_parse_txt_and_sections():
    sample = (
        "Aarav Sharma\n"
        "aarav@example.com | +91 9876543210 | github.com/aaravsharma\n\n"
        "Professional Summary\n"
        "Final-year Computer Science student focused on Python and backend APIs.\n\n"
        "Technical Skills\n"
        "Python, FastAPI, SQL, Docker, Git\n\n"
        "Projects\n"
        "- Built a REST API using FastAPI and SQLite for student course tracking.\n\n"
        "Education\n"
        "B.Tech in Computer Science, 2026\n"
    )
    parsed = parse_resume_bytes(sample.encode("utf-8"), "aarav_resume.txt")
    assert parsed.file_type == "TXT"
    assert parsed.needs_ocr is False
    assert parsed.contact_summary.has_email is True
    assert parsed.contact_summary.has_github is True
    assert "skills" in parsed.sections
    assert "projects" in parsed.sections
    assert "education" in parsed.sections
    assert len(parsed.chunks) >= 2


def test_parse_docx_including_tables():
    from docx import Document

    doc = Document()
    doc.add_paragraph("Priya Nair")
    doc.add_paragraph("Technical Skills")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Languages"
    table.cell(0, 1).text = "Python, SQL"
    doc.add_paragraph("Work Experience")
    doc.add_paragraph("Data Analyst Intern: Automated weekly dashboards in Pandas and Power BI.")

    buf = io.BytesIO()
    doc.save(buf)

    parsed = parse_resume_bytes(buf.getvalue(), "priya_resume.docx")
    assert parsed.file_type == "DOCX"
    assert "Python, SQL" in parsed.raw_text
    assert "skills" in parsed.sections
    assert "experience" in parsed.sections


def test_parse_pdf_text_and_scanned_pdf_detection():
    import fitz

    # 1. Normal text PDF
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Rohan Verma\nTechnical Skills\nPython, PyTorch, NLP, Scikit-learn, Docker\n"
        "Projects\nBuilt a semantic search engine with Sentence Transformers and FastAPI.",
    )
    pdf_bytes = doc.tobytes()
    doc.close()

    parsed = parse_resume_bytes(pdf_bytes, "rohan_resume.pdf")
    assert parsed.file_type == "PDF"
    assert parsed.needs_ocr is False
    assert "PyTorch" in parsed.raw_text

    # 2. Blank / scanned-like PDF with < MIN_PDF_TEXT_CHARS
    empty_doc = fitz.open()
    empty_doc.new_page()
    empty_pdf_bytes = empty_doc.tobytes()
    empty_doc.close()

    scanned = parse_resume_bytes(empty_pdf_bytes, "scanned_scan.pdf")
    assert scanned.needs_ocr is True
    assert "OCR" in scanned.ocr_reason


def test_invalid_and_empty_inputs():
    with pytest.raises(DocumentParseError):
        parse_resume_bytes(b"", "empty.txt")

    with pytest.raises(DocumentParseError):
        parse_resume_bytes(b"hello", "resume.exe")

    with pytest.raises(DocumentParseError):
        parse_resume_bytes(b"not a real pdf", "broken.pdf")

    with pytest.raises(DocumentParseError):
        parse_resume_text("too short")

    with pytest.raises(DocumentParseError):
        parse_job_description("short jd")


def test_long_resume_chunking_bounds():
    long_experience = "\n".join(
        [f"- Implemented automated ETL pipeline stage {i} in Python and SQL for analytics." for i in range(45)]
    )
    sections = detect_resume_sections(f"Work Experience\n{long_experience}")
    chunks = chunk_resume_sections(sections, long_experience, max_words=80, overlap_words=15)
    assert len(chunks) > 1
    assert all(c.word_count <= 80 for c in chunks)


def test_jd_parser_separates_mandatory_and_preferred():
    jd = (
        "Role: Junior Python Backend Developer\n\n"
        "Required Skills:\n"
        "- Strong Python and REST API development experience\n"
        "- Experience with SQL databases such as PostgreSQL\n\n"
        "Responsibilities:\n"
        "- Design and test backend microservices\n\n"
        "Preferred Qualifications:\n"
        "- Familiarity with Docker and CI/CD pipelines is a plus\n"
    )
    parsed = parse_job_description(jd)
    assert parsed.job_title == "Junior Python Backend Developer"
    assert len(parsed.mandatory_requirements) >= 2
    assert len(parsed.preferred_requirements) >= 1
    assert len(parsed.responsibilities) >= 1
    assert any(r.category == "required" for r in parsed.requirements)
    assert any(r.category == "preferred" for r in parsed.requirements)
