"""PDF export routes powered by Playwright Chromium and gated by active subscription."""

import re
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import enforce_standard_rate_limit, get_current_user, require_premium_subscription
from app.database.connection import get_db
from app.models import ExportRecord, Subscription, User
from app.schemas import ResumeData
from app.services.pdf_service import generate_resume_pdf
from app.services.resume_service import get_owned_resume

router = APIRouter(prefix="/resumes/{resume_id}/export", tags=["Exports"])


def _safe_filename(title: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", title).strip("_")
    return f"{cleaned or 'ResumeDxAI_Resume'}.pdf"


@router.post("/pdf")
async def export_resume_pdf(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    _: Subscription = Depends(require_premium_subscription),
    __: None = Depends(enforce_standard_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> Response:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    resume_data = ResumeData.model_validate(resume.data)
    pdf_bytes = await generate_resume_pdf(resume_data)

    export_record = ExportRecord(
        resume_id=resume.id,
        user_id=current_user.id,
        format="pdf",
        template_id=resume_data.layout.template,
        file_size_bytes=len(pdf_bytes),
        status="completed",
    )
    db.add(export_record)
    await db.commit()

    filename = _safe_filename(resume.title)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )
