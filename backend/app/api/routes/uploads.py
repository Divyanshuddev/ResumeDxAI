"""Resume upload (PDF/DOCX), parsing verification, and private document deletion routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import enforce_standard_rate_limit, get_current_user
from app.core.config import get_settings
from app.database.connection import get_db
from app.models import UploadedDocument, User
from app.schemas import ParsedResumeResponse
from app.services.resume_parser import parse_resume_upload
from app.services.resume_service import get_owned_resume
from app.services.storage_service import build_storage_key, get_object_storage

router = APIRouter(prefix="/uploads", tags=["Uploads"])


@router.post("/resume", response_model=ParsedResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    resume_id: UUID | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    _: None = Depends(enforce_standard_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> ParsedResumeResponse:
    if resume_id is not None:
        await get_owned_resume(db, resume_id, current_user.id)

    raw_bytes = await file.read()
    filename = file.filename or "uploaded_resume.pdf"
    parsed_data, method, confidence, raw_preview, uncertain, warnings = await parse_resume_upload(
        filename=filename,
        content_type=file.content_type,
        data=raw_bytes,
    )

    settings = get_settings()
    storage = get_object_storage()
    storage_key = build_storage_key(str(current_user.id), "uploads", filename)
    await storage.put_bytes(
        storage_key,
        raw_bytes,
        file.content_type or "application/octet-stream",
    )

    doc_record = UploadedDocument(
        user_id=current_user.id,
        resume_id=resume_id,
        original_filename=filename[:255],
        content_type=(file.content_type or "application/octet-stream")[:120],
        file_size_bytes=len(raw_bytes),
        storage_key=storage_key,
        storage_provider=settings.storage_provider,
        parsed_payload=parsed_data.model_dump(mode="json"),
        warnings=warnings,
    )
    db.add(doc_record)
    await db.commit()
    await db.refresh(doc_record)

    return ParsedResumeResponse(
        document_id=doc_record.id,
        filename=doc_record.original_filename,
        extraction_method=method,
        confidence=confidence,
        parsed_data=parsed_data,
        raw_text_preview=raw_preview,
        uncertain_fields=uncertain,
        warnings=warnings,
    )


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
async def delete_uploaded_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    doc = await db.scalar(
        select(UploadedDocument).where(
            UploadedDocument.id == document_id,
            UploadedDocument.user_id == current_user.id,
        )
    )
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded document not found.")

    storage = get_object_storage()
    await storage.delete_object(doc.storage_key)
    await db.delete(doc)
    await db.commit()
    return {"message": "Uploaded document deleted."}
