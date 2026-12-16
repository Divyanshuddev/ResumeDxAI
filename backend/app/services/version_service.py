"""Version history, undo, redo, checkpoint, and AI operation revert service."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AIOperation, Resume, ResumeVersion
from app.schemas import ResumeData


async def create_version_snapshot(
    db: AsyncSession,
    resume: Resume,
    change_summary: str,
    *,
    label: str | None = None,
    created_by_ai: bool = False,
) -> ResumeVersion:
    """Persist an immutable snapshot for the next sequential version number."""
    max_version = await db.scalar(
        select(func.max(ResumeVersion.version_number)).where(ResumeVersion.resume_id == resume.id)
    )
    next_version = (max_version or 0) + 1
    snapshot = ResumeData.model_validate(resume.data).model_dump(mode="json")

    version = ResumeVersion(
        resume_id=resume.id,
        version_number=next_version,
        label=label,
        change_summary=change_summary[:400],
        snapshot=snapshot,
        created_by_ai=created_by_ai,
    )
    db.add(version)
    resume.current_version_number = next_version
    resume.last_saved_at = datetime.now(UTC)
    await db.flush()
    return version


async def list_versions(db: AsyncSession, resume_id: UUID) -> list[ResumeVersion]:
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.resume_id == resume_id)
        .order_by(ResumeVersion.version_number.desc())
    )
    return list(result.scalars().all())


async def restore_version(
    db: AsyncSession,
    resume: Resume,
    target_version_number: int,
    *,
    reason: str | None = None,
) -> Resume:
    """Restore resume state to an earlier version while recording a new forward snapshot."""
    target = await db.scalar(
        select(ResumeVersion).where(
            ResumeVersion.resume_id == resume.id,
            ResumeVersion.version_number == target_version_number,
        )
    )
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {target_version_number} not found.",
        )

    validated = ResumeData.model_validate(target.snapshot)
    resume.data = validated.model_dump(mode="json")
    resume.template_id = validated.layout.template
    await create_version_snapshot(
        db,
        resume,
        change_summary=reason or f"Restored to version v{target_version_number}",
        label=f"Restored v{target_version_number}",
        created_by_ai=False,
    )
    await db.commit()
    await db.refresh(resume)
    return resume


async def undo_to_previous_version(db: AsyncSession, resume: Resume) -> Resume:
    """Step back one version in history without destroying newer snapshots."""
    versions = await list_versions(db, resume.id)
    if len(versions) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nothing earlier to undo.",
        )
    current_idx = next(
        (i for i, v in enumerate(versions) if v.version_number == resume.current_version_number),
        0,
    )
    if current_idx + 1 >= len(versions):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already at the oldest saved version.",
        )
    prev_version = versions[current_idx + 1]
    validated = ResumeData.model_validate(prev_version.snapshot)
    resume.data = validated.model_dump(mode="json")
    resume.template_id = validated.layout.template
    resume.current_version_number = prev_version.version_number
    resume.last_saved_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(resume)
    return resume


async def redo_to_next_version(db: AsyncSession, resume: Resume) -> Resume:
    """Step forward one version when user previously undid changes."""
    versions = await list_versions(db, resume.id)
    current_idx = next(
        (i for i, v in enumerate(versions) if v.version_number == resume.current_version_number),
        0,
    )
    if current_idx <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already at the latest version.",
        )
    next_version = versions[current_idx - 1]
    validated = ResumeData.model_validate(next_version.snapshot)
    resume.data = validated.model_dump(mode="json")
    resume.template_id = validated.layout.template
    resume.current_version_number = next_version.version_number
    resume.last_saved_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(resume)
    return resume


async def revert_ai_operation(db: AsyncSession, resume: Resume, operation_id: UUID) -> Resume:
    """Revert resume back to the version before a specific AI operation."""
    op = await db.scalar(
        select(AIOperation).where(AIOperation.id == operation_id, AIOperation.resume_id == resume.id)
    )
    if op is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI operation not found.")

    op.status = "reverted"
    return await restore_version(
        db,
        resume,
        op.version_before,
        reason=f"Reverted AI operation: {op.explanation}",
    )
