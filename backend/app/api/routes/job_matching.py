"""Job description matching and ATS compatibility analysis routes."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import enforce_ai_rate_limit, get_current_user, require_premium_subscription
from app.database.connection import get_db
from app.models import Subscription, User
from app.schemas import JobMatchReport, JobMatchRequest, ResumeData, ResumeOut
from app.services.job_matching_service import analyze_job_match
from app.services.resume_service import get_owned_resume
from app.services.version_service import create_version_snapshot

router = APIRouter(prefix="/resumes/{resume_id}/job-match", tags=["Job Matching"])


@router.post("", response_model=JobMatchReport)
async def match_job_description(
    resume_id: UUID,
    payload: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    _: Subscription = Depends(require_premium_subscription),
    __: None = Depends(enforce_ai_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> JobMatchReport:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    current_data = ResumeData.model_validate(resume.data)

    report, updated_data = analyze_job_match(
        current_data,
        job_description=payload.job_description,
        target_role=payload.target_role,
        apply_truthful_tailoring=payload.apply_truthful_tailoring,
    )

    if payload.apply_truthful_tailoring and report.tailored_applied:
        # Preserve original version automatically before applying tailored summary
        resume.data = updated_data.model_dump(mode="json")
        await create_version_snapshot(
            db,
            resume,
            change_summary=f"Truthfully tailored resume summary for '{report.target_role}'",
            label=f"Tailored: {report.target_role[:40]}",
            created_by_ai=True,
        )
        await db.commit()
        await db.refresh(resume)
        report.updated_resume = ResumeOut.model_validate(resume)

    return report
