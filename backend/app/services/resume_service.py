"""Resume CRUD, ownership validation, and targeted partial updates."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, Resume, User
from app.schemas import ResumeCreate, ResumeData, ResumeUpdate
from app.services.template_catalog import build_default_resume_data, get_template_definition
from app.services.version_service import create_version_snapshot


async def get_owned_resume(db: AsyncSession, resume_id: UUID, user_id: UUID) -> Resume:
    """Fetch resume strictly scoped to owner user_id."""
    resume = await db.scalar(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id)
    )
    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )
    return resume


async def list_user_resumes(
    db: AsyncSession, user_id: UUID, limit: int = 25, offset: int = 0
) -> list[Resume]:
    result = await db.execute(
        select(Resume)
        .where(Resume.user_id == user_id)
        .order_by(Resume.updated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def create_resume(
    db: AsyncSession, user: User, payload: ResumeCreate
) -> Resume:
    data = payload.data or build_default_resume_data(
        template_id=payload.template_id,
        full_name=user.full_name,
    )
    if payload.template_id != data.layout.template:
        tpl = get_template_definition(payload.template_id)
        data.layout.template = payload.template_id
        data.layout.primaryColor = tpl["default_layout"]["primaryColor"]

    resume = Resume(
        user_id=user.id,
        title=payload.title.strip() or "Untitled Resume",
        template_id=data.layout.template,
        data=data.model_dump(mode="json"),
        current_version_number=1,
    )
    db.add(resume)
    await db.flush()

    await create_version_snapshot(
        db,
        resume,
        change_summary="Initial resume created",
        label="Initial Version",
        created_by_ai=False,
    )

    conv = Conversation(
        resume_id=resume.id,
        user_id=user.id,
        title=f"{resume.title} Assistant",
    )
    db.add(conv)
    await db.commit()
    await db.refresh(resume)
    return resume


async def update_resume(
    db: AsyncSession, resume: Resume, payload: ResumeUpdate
) -> Resume:
    """Apply full or targeted layout/section update and record version snapshot."""
    current = ResumeData.model_validate(resume.data)
    changes_desc: list[str] = []

    if payload.title is not None and payload.title.strip() != resume.title:
        resume.title = payload.title.strip()
        changes_desc.append(f"Renamed resume to '{resume.title}'")

    if payload.data is not None:
        current = payload.data
        changes_desc.append("Updated resume content")

    if payload.template_id is not None and payload.template_id != current.layout.template:
        tpl = get_template_definition(payload.template_id)
        current.layout.template = payload.template_id
        current.layout.columns = tpl["default_layout"]["columns"]
        current.layout.primaryColor = tpl["default_layout"]["primaryColor"]
        current.layout.fontFamily = tpl["default_layout"]["fontFamily"]
        current.layout.headingStyle = tpl["default_layout"]["headingStyle"]
        changes_desc.append(f"Switched template to {tpl['name']}")

    if payload.layout_patch:
        merged_layout = current.layout.model_dump()
        merged_layout.update(payload.layout_patch)
        current.layout = current.layout.model_validate(merged_layout)
        changes_desc.append("Updated layout styling")

    if payload.section_patch:
        raw = current.model_dump()
        for key, value in payload.section_patch.items():
            if key in raw and key != "layout":
                raw[key] = value
        current = ResumeData.model_validate(raw)
        changes_desc.append(f"Updated {', '.join(payload.section_patch.keys())}")

    resume.data = current.model_dump(mode="json")
    resume.template_id = current.layout.template

    summary = payload.change_summary or ("; ".join(changes_desc) if changes_desc else "Saved changes")
    await create_version_snapshot(
        db,
        resume,
        change_summary=summary,
        label=payload.checkpoint_label,
        created_by_ai=False,
    )
    await db.commit()
    await db.refresh(resume)
    return resume
