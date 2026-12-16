"""AI operations, HTML sanitization, resume upload parsing, job matching, and Playwright PDF tests."""

import io

import httpx
import pymupdf
import pytest
from docx import Document as DocxDocument
from httpx import AsyncClient

from app.core.config import Settings, get_settings
from app.schemas import ResumeData, StructuredAIOperation
from app.services.ai_operations import apply_validated_operations
from app.services.ai_service import _extract_json_object, generate_resume_ai_response
from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_ai_operation_validation_and_destructive_confirmation():
    base = ResumeData.model_validate(
        {
            "personalInfo": {"fullName": "Alex Johnson"},
            "summary": "Experienced engineer.",
            "certifications": [{"id": "c1", "name": "AWS Certified Developer"}],
        }
    )

    # Raw HTML in AI strings must be stripped
    updated, applied, pending = apply_validated_operations(
        base,
        [
            StructuredAIOperation(
                operation="update_summary",
                changes={"summary": "<script>alert(1)</script>Built scalable Python APIs."},
                explanation="Updated summary safely",
            ),
            StructuredAIOperation(
                operation="remove_section",
                changes={"section": "certifications"},
                explanation="Remove certifications",
            ),
        ],
        confirm_destructive=False,
    )
    assert "<script>" not in updated.summary
    assert "Built scalable Python APIs." in updated.summary
    assert len(applied) == 1
    assert len(pending) == 1
    assert len(updated.certifications) == 1  # Not deleted without confirmation

    # Confirmed destructive removal succeeds
    updated2, applied2, pending2 = apply_validated_operations(
        updated,
        [
            StructuredAIOperation(
                operation="remove_section",
                changes={"section": "certifications"},
                explanation="Confirmed removal of certifications",
            )
        ],
        confirm_destructive=True,
    )
    assert len(pending2) == 0
    assert len(applied2) == 1
    assert updated2.certifications == []


@pytest.mark.asyncio
async def test_ai_chat_design_and_revert_flow(client: AsyncClient):
    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    resume = (
        await client.post("/api/v1/resumes", headers=headers, json={"title": "AI Test Resume"})
    ).json()
    resume_id = resume["id"]

    # Send layout + section order prompt
    chat_resp = await client.post(
        f"/api/v1/resumes/{resume_id}/chat",
        headers=headers,
        json={"message": "Change the resume to a two-column layout and use a black and blue theme and move skills above projects."},
    )
    assert chat_resp.status_code == 200, chat_resp.text
    body = chat_resp.json()
    updated_layout = body["updated_resume"]["data"]["layout"]
    assert updated_layout["columns"] == 2
    assert updated_layout["primaryColor"] == "#1D4ED8"
    order = body["updated_resume"]["data"]["sectionOrder"]
    assert order.index("skills") < order.index("projects")
    assert len(body["applied_operations"]) >= 1

    # Revert the first applied AI operation
    op_id = body["applied_operations"][0]["id"]
    reverted = await client.post(
        f"/api/v1/resumes/{resume_id}/operations/{op_id}/revert",
        headers=headers,
    )
    assert reverted.status_code == 200
    assert reverted.json()["data"]["layout"]["columns"] == 1


@pytest.mark.asyncio
async def test_upload_docx_and_pdf_and_reject_invalid(client: AsyncClient):
    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Reject non-PDF/DOCX
    bad = await client.post(
        "/api/v1/uploads/resume",
        headers=headers,
        files={"file": ("malware.exe", b"MZ12345", "application/octet-stream")},
    )
    assert bad.status_code == 400

    # Valid DOCX
    doc = DocxDocument()
    doc.add_paragraph("Priya Sharma")
    doc.add_paragraph("priya.sharma@example.com | +91 9876543210")
    doc.add_paragraph("Skills")
    doc.add_paragraph("Python, FastAPI, PostgreSQL, Next.js")
    doc.add_paragraph("Experience")
    doc.add_paragraph("Backend Engineer | TechCorp | 2023 - Present")
    doc.add_paragraph("• Built async REST APIs with FastAPI and PostgreSQL.")
    buf = io.BytesIO()
    doc.save(buf)

    ok_docx = await client.post(
        "/api/v1/uploads/resume",
        headers=headers,
        files={
            "file": (
                "priya_resume.docx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert ok_docx.status_code == 201, ok_docx.text
    parsed = ok_docx.json()
    assert parsed["parsed_data"]["personalInfo"]["email"] == "priya.sharma@example.com"
    assert "Python" in parsed["parsed_data"]["skills"]

    # Valid PDF upload check
    pdf_doc = pymupdf.open()
    page = pdf_doc.new_page()
    page.insert_text(
        (72, 72),
        "Priya Sharma\npriya.sharma@example.com\nSummary\nSenior Python developer with 5 years of experience building scalable APIs.\nSkills\nPython, FastAPI, PostgreSQL",
    )
    pdf_bytes = pdf_doc.tobytes()
    pdf_doc.close()

    ok_pdf = await client.post(
        "/api/v1/uploads/resume",
        headers=headers,
        files={"file": ("priya_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert ok_pdf.status_code == 201, ok_pdf.text
    parsed_pdf = ok_pdf.json()
    assert parsed_pdf["parsed_data"]["personalInfo"]["email"] == "priya.sharma@example.com"
    assert "Python" in parsed_pdf["parsed_data"]["skills"]

    # Delete uploaded document cleanly
    del_resp = await client.delete(f"/api/v1/uploads/{parsed['document_id']}", headers=headers)
    assert del_resp.status_code == 200
    del_pdf = await client.delete(f"/api/v1/uploads/{parsed_pdf['document_id']}", headers=headers)
    assert del_pdf.status_code == 200


@pytest.mark.asyncio
async def test_job_matching_and_playwright_pdf_export(client: AsyncClient):
    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    resume = (
        await client.post(
            "/api/v1/resumes",
            headers=headers,
            json={
                "title": "Python AI Engineer Resume",
                "data": {
                    "personalInfo": {
                        "fullName": "Alex Johnson",
                        "jobTitle": "Software Engineer",
                        "email": "alex@example.com",
                        "phone": "+91 9000011111",
                    },
                    "summary": "Backend engineer specializing in Python and FastAPI.",
                    "skills": ["Python", "FastAPI", "PostgreSQL"],
                    "experience": [
                        {
                            "id": "e1",
                            "company": "Acme Labs",
                            "role": "Backend Engineer",
                            "startDate": "2022",
                            "endDate": "Present",
                            "current": True,
                            "bullets": ["Engineered Python FastAPI microservices backed by PostgreSQL."],
                        }
                    ],
                    "education": [],
                    "projects": [],
                    "certifications": [],
                    "achievements": [],
                    "languages": [],
                },
            },
        )
    ).json()
    resume_id = resume["id"]

    # Job match analysis
    jm = await client.post(
        f"/api/v1/resumes/{resume_id}/job-match",
        headers=headers,
        json={
            "target_role": "Python AI Engineer",
            "job_description": "We need a Python AI Engineer experienced with FastAPI, PostgreSQL, Docker, and Kubernetes.",
            "apply_truthful_tailoring": True,
        },
    )
    assert jm.status_code == 200, jm.text
    report = jm.json()
    assert "Python" in report["matched_skills"]
    assert "Kubernetes" in report["missing_skills"]
    assert "does not guarantee" in report["disclaimer"].lower()
    # Truthful tailoring must NOT invent missing Docker/Kubernetes into skills
    assert "Kubernetes" not in report["updated_resume"]["data"]["skills"]

    # Playwright PDF Export with selectable text
    pdf_resp = await client.post(f"/api/v1/resumes/{resume_id}/export/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")

    doc = pymupdf.open(stream=pdf_resp.content, filetype="pdf")
    extracted = "\n".join(page.get_text("text") for page in doc)
    doc.close()
    assert "Alex Johnson" in extracted
    assert "FastAPI" in extracted


@pytest.mark.asyncio
async def test_openrouter_provider_handles_fenced_json_and_400_fallback(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openrouter")
    monkeypatch.setenv("AI_API_KEY", "sk-or-test-key")
    monkeypatch.setenv("AI_MODEL", "anthropic/claude-3.5-sonnet")
    monkeypatch.delenv("AI_BASE_URL", raising=False)
    get_settings.cache_clear()

    calls: list[dict] = []

    async def fake_post(self, url: str, headers: dict | None = None, json: dict | None = None):
        calls.append({"url": url, "headers": headers or {}, "json": json or {}})
        req = httpx.Request("POST", url)
        # First request with response_format returns 400 to verify automatic retry
        if json and "response_format" in json:
            return httpx.Response(400, request=req, json={"error": "response_format unsupported"})
        return httpx.Response(
            200,
            request=req,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '```json\n{"assistant_message":"Updated name size.","operations":[{"operation":"update_layout","changes":{"nameSize":30},"explanation":"Increased name size to 30pt."}],"suggestions":[],"missing_info_questions":[],"ats_warnings":[]}\n```'
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    try:
        result = await generate_resume_ai_response(
            user_message="Increase my name's font size",
            resume_data=ResumeData(),
        )
        assert result.provider == "openrouter"
        assert result.operations[0].changes["nameSize"] == 30
        assert len(calls) == 2
        assert calls[0]["url"] == "https://openrouter.ai/api/v1/chat/completions"
        assert calls[0]["headers"]["Authorization"] == "Bearer sk-or-test-key"
        assert calls[0]["headers"]["X-Title"] == "ResumeDxAI"
        assert calls[1]["json"]["model"] == "anthropic/claude-3.5-sonnet"
        assert "response_format" not in calls[1]["json"]
    finally:
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_deterministic_boundaries_think_strip_and_prod_settings():
    parsed = _extract_json_object(
        '<think>reasoning trace</think>\n{"assistant_message":"ok","operations":[]}'
    )
    assert parsed["assistant_message"] == "ok"

    res = await generate_resume_ai_response(
        user_message="My name is Priya Nair and change to a two-column layout and add Python, FastAPI to skills.",
        resume_data=ResumeData(),
    )
    ops = {op.operation: op.changes for op in res.operations}
    assert ops["update_personal_info"]["fullName"] == "Priya Nair"
    assert ops["update_layout"]["columns"] == 2
    assert ops["add_skills"]["skills"] == ["Python", "FastAPI"]

    prod = Settings(
        environment="production",
        secret_key="a-very-strong-production-secret-key-over-32-chars",
        frontend_url="https://resumedxai.vercel.app",
        database_url="postgresql://user:pass@ep-demo-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require",
        storage_provider="memory_dev",
    )
    assert "channel_binding" not in prod.database_url
    assert "sslmode=require" in prod.sync_database_url
