"""Resume upload validation and structured extraction from PDF, DOCX, and scanned OCR PDFs."""

import asyncio
import io
import re
import shutil
import uuid
from typing import Literal

import pymupdf
from docx import Document as DocxDocument
from fastapi import HTTPException, status
from PIL import Image

from app.core.config import get_settings
from app.core.security import sanitize_untrusted_text
from app.schemas import (
    CertificationItem,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    ResumeData,
)
from app.services.template_catalog import build_default_resume_data

ALLOWED_EXTENSIONS = {"pdf", "docx"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
}

EMAIL_RE = re.compile(r"[\w.+-]+@(?:[\w-]+\.)+[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4}")
LINKEDIN_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/[\w-]+/?|linkedin\.com/in/[\w-]+", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s,;|]+", re.IGNORECASE)

SECTION_HEADERS = {
    "summary": {"summary", "professional summary", "profile", "about", "objective", "career summary"},
    "experience": {"experience", "work experience", "employment", "work history", "professional experience"},
    "education": {"education", "academic background", "academics", "qualifications"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "tech stack"},
    "projects": {"projects", "key projects", "personal projects", "selected projects"},
    "certifications": {"certifications", "certificates", "licenses"},
    "achievements": {"achievements", "awards", "honors", "accomplishments"},
    "languages": {"languages"},
}


def validate_uploaded_file(filename: str, content_type: str | None, data: bytes) -> str:
    """Validate file size, extension, MIME type, and binary magic bytes."""
    settings = get_settings()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(data) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_size_bytes // (1024 * 1024)} MB maximum limit.",
        )

    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) and Word (.docx) resumes are supported.",
        )

    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type '{content_type}'.",
        )

    if ext == "pdf" and not data.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header.",
        )
    if ext == "docx" and not data.startswith(b"PK"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid DOCX archive header.",
        )
    return ext


def _extract_pdf_sync(data: bytes) -> tuple[str, str, list[str]]:
    """Extract text via PyMuPDF and trigger OCR when pages appear scanned."""
    warnings: list[str] = []
    doc = pymupdf.open(stream=data, filetype="pdf")
    try:
        pages_text = [page.get_text("text") for page in doc]
        joined = "\n".join(pages_text).strip()
        if len(joined) >= 80:
            return joined, "pymupdf_text", warnings

        # Scanned PDF path -> rasterize pages & OCR
        tesseract_bin = shutil.which("tesseract")
        if tesseract_bin:
            import pytesseract

            ocr_pages: list[str] = []
            for page in doc:
                pix = page.get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_pages.append(pytesseract.image_to_string(img))
            ocr_text = "\n".join(ocr_pages).strip()
            if ocr_text:
                warnings.append("PDF appeared scanned; extracted text via Tesseract OCR. Please verify all fields carefully.")
                return ocr_text, "pymupdf_ocr_tesseract", warnings

        warnings.append(
            "PDF contained minimal selectable text and system OCR engine was unavailable; partial text retained for manual review."
        )
        return joined, "pymupdf_partial", warnings
    finally:
        doc.close()


def _extract_docx_sync(data: bytes) -> tuple[str, str, list[str]]:
    doc = DocxDocument(io.BytesIO(data))
    lines: list[str] = []
    for para in doc.paragraphs:
        if para.text.strip():
            lines.append(para.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                lines.append(" | ".join(cells))
    return "\n".join(lines).strip(), "python_docx", []


def _classify_heading(line: str) -> str | None:
    normalized = re.sub(r"[:\-\s]+$", "", line.strip().lower())
    for section, aliases in SECTION_HEADERS.items():
        if normalized in aliases:
            return section
    return None


def _parse_text_to_resume(raw_text: str) -> tuple[ResumeData, list[str], list[str]]:
    """Convert raw extracted resume text into structured ResumeData without discarding uncertain lines."""
    clean_text = sanitize_untrusted_text(raw_text, max_length=50000)
    lines = [line.strip() for line in clean_text.splitlines() if line.strip()]
    resume = build_default_resume_data(full_name="")
    uncertain: list[str] = []
    warnings: list[str] = []

    email_m = EMAIL_RE.search(clean_text)
    if email_m:
        resume.personalInfo.email = email_m.group(0)
    else:
        uncertain.append("personalInfo.email")

    phone_m = PHONE_RE.search(clean_text)
    if phone_m:
        resume.personalInfo.phone = phone_m.group(0).strip()
    else:
        uncertain.append("personalInfo.phone")

    li_m = LINKEDIN_RE.search(clean_text)
    if li_m:
        url = li_m.group(0)
        resume.personalInfo.linkedin = url if url.startswith("http") else f"https://{url}"

    for url_m in URL_RE.findall(clean_text):
        if "linkedin.com" not in url_m.lower():
            resume.personalInfo.portfolio = url_m
            break

    # Name heuristic: first non-contact short line at top
    if lines:
        first = lines[0]
        if "@" not in first and len(first.split()) <= 5 and _classify_heading(first) is None:
            resume.personalInfo.fullName = first[:100]
        else:
            uncertain.append("personalInfo.fullName")
    else:
        uncertain.append("personalInfo.fullName")

    if len(lines) > 1:
        second = lines[1]
        if "@" not in second and not PHONE_RE.search(second) and _classify_heading(second) is None and len(second) <= 90:
            resume.personalInfo.jobTitle = second

    # Bucket lines by detected headings
    buckets: dict[str, list[str]] = {k: [] for k in SECTION_HEADERS}
    unclassified: list[str] = []
    current_section: str | None = None

    for idx, line in enumerate(lines):
        detected = _classify_heading(line)
        if detected:
            current_section = detected
            continue
        if current_section is None:
            if idx >= 2 and "@" not in line and not PHONE_RE.search(line):
                unclassified.append(line)
        else:
            buckets[current_section].append(line)

    if buckets["summary"]:
        resume.summary = " ".join(buckets["summary"])[:2400]
    elif unclassified:
        resume.summary = " ".join(unclassified[:4])[:2400]
        warnings.append("Placed top unclassified text into Summary for your review so nothing was discarded.")

    if buckets["skills"]:
        raw_skill_tokens = re.split(r"[,|•;/·]", " ".join(buckets["skills"]))
        resume.skills = [s.strip(" .-:") for s in raw_skill_tokens if 1 < len(s.strip(" .-:")) <= 48]

    if buckets["experience"]:
        current_exp: ExperienceItem | None = None
        for line in buckets["experience"]:
            clean_bullet = line.lstrip("•-*▪– ").strip()
            is_bullet = line.startswith(("•", "-", "*", "▪"))
            if not is_bullet and ("|" in line or " at " in line.lower() or re.search(r"\b20\d{2}\b|\b19\d{2}\b", line)):
                if current_exp is not None:
                    resume.experience.append(current_exp)
                parts = [p.strip() for p in re.split(r"\||—|–| - ", line) if p.strip()]
                role = parts[0] if parts else line[:120]
                company = parts[1] if len(parts) > 1 else "Company (verify)"
                dates = parts[2] if len(parts) > 2 else ""
                current_exp = ExperienceItem(
                    id=f"exp_{uuid.uuid4().hex[:8]}",
                    role=role[:140],
                    company=company[:140],
                    startDate=dates[:50],
                    bullets=[],
                )
            elif current_exp is not None:
                current_exp.bullets.append(clean_bullet)
            else:
                current_exp = ExperienceItem(
                    id=f"exp_{uuid.uuid4().hex[:8]}",
                    role="Experience Entry (verify)",
                    company="Organization (verify)",
                    bullets=[clean_bullet],
                )
        if current_exp is not None:
            resume.experience.append(current_exp)
    else:
        uncertain.append("experience")

    if buckets["projects"]:
        current_proj: ProjectItem | None = None
        for line in buckets["projects"]:
            clean_line = line.lstrip("•-*▪– ").strip()
            is_bullet = line.startswith(("•", "-", "*", "▪"))
            if not is_bullet and len(clean_line) <= 95:
                if current_proj is not None:
                    resume.projects.append(current_proj)
                current_proj = ProjectItem(
                    id=f"proj_{uuid.uuid4().hex[:8]}",
                    name=clean_line[:140],
                    bullets=[],
                )
            elif current_proj is not None:
                current_proj.bullets.append(clean_line)
            else:
                current_proj = ProjectItem(
                    id=f"proj_{uuid.uuid4().hex[:8]}",
                    name="Imported Project (verify)",
                    description=clean_line[:1000],
                )
        if current_proj is not None:
            resume.projects.append(current_proj)

    if buckets["education"]:
        for line in buckets["education"]:
            parts = [p.strip() for p in re.split(r"\||,| - ", line) if p.strip()]
            resume.education.append(
                EducationItem(
                    id=f"edu_{uuid.uuid4().hex[:8]}",
                    degree=parts[0][:140] if parts else line[:140],
                    institution=parts[1][:140] if len(parts) > 1 else "Institution (verify)",
                    endDate=parts[2][:40] if len(parts) > 2 else "",
                )
            )
    else:
        uncertain.append("education")

    if buckets["certifications"]:
        for line in buckets["certifications"]:
            resume.certifications.append(
                CertificationItem(
                    id=f"cert_{uuid.uuid4().hex[:8]}",
                    name=line.lstrip("•-* ").strip()[:160],
                )
            )

    if buckets["achievements"]:
        resume.achievements = [item.lstrip("•-* ").strip() for item in buckets["achievements"] if item.strip()]

    if buckets["languages"]:
        lang_tokens = re.split(r"[,|•;]", " ".join(buckets["languages"]))
        resume.languages = [lang.strip() for lang in lang_tokens if lang.strip()]

    return ResumeData.model_validate(resume.model_dump()), uncertain, warnings


async def parse_resume_upload(
    filename: str, content_type: str | None, data: bytes
) -> tuple[ResumeData, str, Literal["high", "medium", "low"], str, list[str], list[str]]:
    """Parse uploaded PDF/DOCX bytes asynchronously and return structured data + verification info."""
    ext = validate_uploaded_file(filename, content_type, data)
    if ext == "pdf":
        raw_text, method, extract_warnings = await asyncio.to_thread(_extract_pdf_sync, data)
    else:
        raw_text, method, extract_warnings = await asyncio.to_thread(_extract_docx_sync, data)

    parsed_data, uncertain, parse_warnings = _parse_text_to_resume(raw_text)
    all_warnings = extract_warnings + parse_warnings

    if len(raw_text) < 50:
        confidence: Literal["high", "medium", "low"] = "low"
        all_warnings.append("Very little readable text was detected in the file. Review carefully before importing.")
    elif len(uncertain) >= 3:
        confidence = "medium"
    else:
        confidence = "high"

    return parsed_data, method, confidence, raw_text[:2000], uncertain, all_warnings
