"""Conversation and chat endpoints."""

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import AuthDep
from app.database.session import get_db
from app.models.conversation import Conversation, Message
from app.modules.memory.service import MemoryService
from app.modules.rag.engine import RAGEngine
from app.schemas.conversation import (
    ChatRequest,
    ConversationCreate,
    ConversationDetail,
    ConversationRead,
    MessageRead,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=ConversationRead)
async def create_conversation(
    data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> Conversation:
    conv = Conversation(title=data.title, mode=data.mode)
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


@router.get("", response_model=list[ConversationRead])
async def list_conversations(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> list[Conversation]:
    stmt = (
        select(Conversation)
        .order_by(Conversation.updated_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> Conversation:
    stmt = (
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .options(selectinload(Conversation.messages))
    )
    result = await db.execute(stmt)
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.delete(conv)
    await db.commit()
    return {"status": "deleted"}


@router.get("/{conversation_id}/messages", response_model=list[MessageRead])
async def list_messages(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> list[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("/{conversation_id}/messages")
async def send_message(
    conversation_id: uuid.UUID,
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> Any:
    stmt = (
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .options(selectinload(Conversation.messages))
    )
    result = await db.execute(stmt)
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Save user message
    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=data.content,
    )
    db.add(user_msg)
    await db.flush()

    # Build history
    history = [{"role": m.role, "content": m.content} for m in conv.messages]
    history.append({"role": "user", "content": data.content})

    # Retrieve memories
    memories: list[str] = []
    if data.use_memory:
        mem_svc = MemoryService(db)
        memories = await mem_svc.get_relevant(data.content)

    rag = RAGEngine(db)

    if data.stream:
        async def event_stream():
            full_answer = []
            sources: list[dict] = []
            async for token, src in rag.answer_stream(
                query=data.content,
                mode=conv.mode,
                history=history[:-1],
                memories=memories,
                model=data.model,
                use_rag=data.use_rag,
            ):
                if src is not None:
                    sources = src
                    yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
                elif token:
                    full_answer.append(token)
                    yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            answer_text = "".join(full_answer)
            assistant_msg = Message(
                conversation_id=conv.id,
                role="assistant",
                content=answer_text,
                metadata_={"sources": sources},
            )
            db.add(assistant_msg)
            await db.commit()
            yield f"data: {json.dumps({'type': 'done', 'message_id': str(assistant_msg.id)})}\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    # Non-streaming
    answer, sources = await rag.answer(
        query=data.content,
        mode=conv.mode,
        history=history[:-1],
        memories=memories,
        model=data.model,
        use_rag=data.use_rag,
    )
    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=answer,
        metadata_={"sources": sources},
    )
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)
    return {
        "message": MessageRead.model_validate(assistant_msg),
        "sources": sources,
    }
