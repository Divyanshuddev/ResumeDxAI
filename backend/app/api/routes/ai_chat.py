"""AI Chatbot conversation history, streaming SSE, and structured resume operation routes."""

import json
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import enforce_ai_rate_limit, get_current_user, require_premium_subscription
from app.database.connection import get_db
from app.models import AIOperation, ChatMessage, Conversation, Subscription, User
from app.schemas import ChatMessageOut, ChatRequest, ChatTurnResponse, ResumeData, ResumeOut
from app.services.ai_operations import apply_validated_operations
from app.services.ai_service import generate_resume_ai_response, stream_text_tokens
from app.services.resume_service import get_owned_resume
from app.services.version_service import create_version_snapshot

router = APIRouter(prefix="/resumes/{resume_id}/chat", tags=["AI Assistant"])


async def _get_or_create_conversation(
    db: AsyncSession, resume_id: UUID, user_id: UUID, title: str
) -> Conversation:
    conv = await db.scalar(
        select(Conversation).where(
            Conversation.resume_id == resume_id,
            Conversation.user_id == user_id,
        )
    )
    if conv is None:
        conv = Conversation(resume_id=resume_id, user_id=user_id, title=f"{title} Assistant")
        db.add(conv)
        await db.flush()
    return conv


@router.get("", response_model=list[ChatMessageOut])
async def get_chat_history(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatMessageOut]:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    conv = await _get_or_create_conversation(db, resume.id, current_user.id, resume.title)
    messages = (
        await db.execute(
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conv.id)
            .order_by(ChatMessage.created_at.asc())
        )
    ).scalars().all()
    return [ChatMessageOut.model_validate(m) for m in messages]


async def _execute_chat_turn(
    db: AsyncSession,
    *,
    resume_id: UUID,
    current_user: User,
    payload: ChatRequest,
) -> dict[str, Any]:
    resume = await get_owned_resume(db, resume_id, current_user.id)
    conv = await _get_or_create_conversation(db, resume.id, current_user.id, resume.title)

    prior_msgs = (
        await db.execute(
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conv.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(8)
        )
    ).scalars().all()
    history_payload = [
        {"role": m.role, "content": m.content} for m in reversed(prior_msgs)
    ]

    user_msg = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
        meta={"selected_section": payload.selected_section},
    )
    db.add(user_msg)
    await db.flush()

    resume_model = ResumeData.model_validate(resume.data)
    ai_envelope = await generate_resume_ai_response(
        user_message=payload.message,
        resume_data=resume_model,
        selected_section=payload.selected_section,
        recent_history=history_payload,
    )

    version_before = resume.current_version_number
    updated_data, applied_ops, pending_confirmations = apply_validated_operations(
        resume_model,
        ai_envelope.operations,
        confirm_destructive=payload.confirm_destructive,
    )

    recorded_ops: list[dict[str, Any]] = []
    if applied_ops:
        resume.data = updated_data.model_dump(mode="json")
        resume.template_id = updated_data.layout.template
        summary_text = "; ".join(op["explanation"] for op in applied_ops)[:400]
        new_version = await create_version_snapshot(
            db,
            resume,
            change_summary=summary_text,
            created_by_ai=True,
        )
        version_after = new_version.version_number
    else:
        version_after = version_before

    assistant_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=ai_envelope.assistant_message,
        meta={
            "provider": ai_envelope.provider,
            "suggestions": ai_envelope.suggestions,
            "missing_info_questions": ai_envelope.missing_info_questions,
            "ats_warnings": ai_envelope.ats_warnings,
            "pending_confirmations": pending_confirmations,
            "applied_operations": [],
        },
    )
    db.add(assistant_msg)
    await db.flush()

    for op in applied_ops:
        if op["operation"] == "no_op":
            continue
        ai_op = AIOperation(
            resume_id=resume.id,
            message_id=assistant_msg.id,
            version_before=version_before,
            version_after=version_after,
            operation_type=op["operation"],
            changes=op["changes"],
            explanation=op["explanation"][:500],
            status="applied",
        )
        db.add(ai_op)
        await db.flush()
        recorded_ops.append(
            {
                "id": str(ai_op.id),
                "operation": ai_op.operation_type,
                "changes": ai_op.changes,
                "explanation": ai_op.explanation,
                "version_before": version_before,
                "version_after": version_after,
            }
        )

    assistant_msg.meta = {
        **assistant_msg.meta,
        "applied_operations": recorded_ops,
    }

    await db.commit()
    await db.refresh(resume)
    await db.refresh(user_msg)
    await db.refresh(assistant_msg)

    return {
        "user_message": ChatMessageOut.model_validate(user_msg),
        "assistant_message": ChatMessageOut.model_validate(assistant_msg),
        "applied_operations": recorded_ops,
        "pending_confirmations": pending_confirmations,
        "updated_resume": ResumeOut.model_validate(resume),
        "suggestions": ai_envelope.suggestions,
        "missing_info_questions": ai_envelope.missing_info_questions,
        "ats_warnings": ai_envelope.ats_warnings,
    }


@router.post("", response_model=ChatTurnResponse, status_code=status.HTTP_200_OK)
async def send_chat_message(
    resume_id: UUID,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    _: Subscription = Depends(require_premium_subscription),
    __: None = Depends(enforce_ai_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> ChatTurnResponse:
    result = await _execute_chat_turn(
        db,
        resume_id=resume_id,
        current_user=current_user,
        payload=payload,
    )
    return ChatTurnResponse(**result)


@router.post("/stream")
async def stream_chat_message(
    resume_id: UUID,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    _: Subscription = Depends(require_premium_subscription),
    __: None = Depends(enforce_ai_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    result = await _execute_chat_turn(
        db,
        resume_id=resume_id,
        current_user=current_user,
        payload=payload,
    )

    async def event_stream():
        assistant_msg: ChatMessageOut = result["assistant_message"]
        async for chunk in stream_text_tokens(assistant_msg.content):
            yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"

        final_payload = {
            "type": "complete",
            "user_message": result["user_message"].model_dump(mode="json"),
            "assistant_message": result["assistant_message"].model_dump(mode="json"),
            "applied_operations": result["applied_operations"],
            "pending_confirmations": result["pending_confirmations"],
            "updated_resume": result["updated_resume"].model_dump(mode="json"),
            "suggestions": result["suggestions"],
            "missing_info_questions": result["missing_info_questions"],
            "ats_warnings": result["ats_warnings"],
        }
        yield f"data: {json.dumps(final_payload)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
