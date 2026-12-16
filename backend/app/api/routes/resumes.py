"""Resume CRUD, undo/redo, checkpoints, version restore, and AI operation revert routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import enforce_standard_rate_limit, get_current_user
from app.database.connection import get_db
from app.models import UploadedDocument, User
from app.schemas import (
    CheckpointRequest,
    ResumeCreate,
    ResumeListItem,
    ResumeOut,
    ResumeUpdate,
    ResumeVersionOut,
)
from app.services.resume_service import (
    create_resume,
    get_owned_resume,
    list_user_resumes,
    update_resume,
)
from app.services.storage_service import get_object_storage
from app.services.version_service import (
    create_version_snapshot,
    list_versions,
    redo_to_next_version,
    restore_version,
    revert_ai_operation,
    undo_to_previous_version,
)

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.get("", response_model=list[ResumeListItem])
async def get_resumes(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ResumeListItem]:
    items = await list_user_resumes(db, current_user.id, limit=limit, offset=offset)
    return [ResumeListItem.model_validate(item) for item in items]


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def create_new_resume(
    payload: ResumeCreate,
    current_user: User = Depends(get_current_user),
    _: None = Depends(enforce_standard_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> ResumeOut:
    resume = await create_resume(db, current_user, payload)
    return ResumeOut.model_validate(resume)


@router.get("/{resume_id}", response_model=ResumeOut)
async def get_resume_detail(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeOut:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    return ResumeOut.model_validate(resume)


@router.patch("/{resume_id}", response_model=ResumeOut)
async def patch_resume(
    resume_id: UUID,
    payload: ResumeUpdate,
    current_user: User = Depends(get_current_user),
    _: None = Depends(enforce_standard_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> ResumeOut:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    updated = await update_resume(db, resume, payload)
    return ResumeOut.model_validate(updated)


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
async def delete_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    resume = await get_owned_resume(db, resume_id, current_user.id)

    # Also clean up associated uploaded documents and private object storage files
    docs = (
        await db.execute(
            select(UploadedDocument).where(
                UploadedDocument.resume_id == resume.id,
                UploadedDocument.user_id == current_user.id,
            )
        )
    ).scalars().all()
    storage = get_object_storage()
    for doc in docs:
        await storage.delete_object(doc.storage_key)
        await db.delete(doc)

    await db.delete(resume)
    await db.commit()
    return {"message": "Resume and associated stored files deleted."}


@router.get("/{resume_id}/versions", response_model=list[ResumeVersionOut])
async def get_resume_versions(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ResumeVersionOut]:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    versions = await list_versions(db, resume.id)
    return [ResumeVersionOut.model_validate(v) for v in versions]


@router.post("/{resume_id}/checkpoints", response_model=ResumeVersionOut, status_code=status.HTTP_201_CREATED)
async def save_checkpoint(
    resume_id: UUID,
    payload: CheckpointRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeVersionOut:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    version = await create_version_snapshot(
        db,
        resume,
        change_summary=payload.change_summary,
        label=payload.label,
        created_by_ai=False,
    )
    await db.commit()
    await db.refresh(version)
    return ResumeVersionOut.model_validate(version)


@router.post("/{resume_id}/undo", response_model=ResumeOut)
async def undo_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeOut:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    updated = await undo_to_previous_version(db, resume)
    return ResumeOut.model_validate(updated)


@router.post("/{resume_id}/redo", response_model=ResumeOut)
async def redo_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeOut:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    updated = await redo_to_next_version(db, resume)
    return ResumeOut.model_validate(updated)


@router.post("/{resume_id}/versions/{version_number}/restore", response_model=ResumeOut)
async def restore_resume_version(
    resume_id: UUID,
    version_number: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeOut:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    updated = await restore_version(db, resume, version_number)
    return ResumeOut.model_validate(updated)


@router.post("/{resume_id}/operations/{operation_id}/revert", response_model=ResumeOut)
async def revert_operation(
    resume_id: UUID,
    operation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResumeOut:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    updated = await revert_ai_operation(db, resume, operation_id)
    return ResumeOut.model_validate(updated)
