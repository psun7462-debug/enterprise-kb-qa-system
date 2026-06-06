from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.models.chat import ChatSession
from app.schemas.chat import ChatAskRequest, ChatAskResponse, ChatSessionCreate, ChatSessionDetail, ChatSessionRead
from app.services.knowledge_base_service import get_user_knowledge_base
from app.services.rag_service import answer_question, stream_answer_question

router = APIRouter()


@router.post("/sessions", response_model=ChatSessionRead, status_code=status.HTTP_201_CREATED)
def create_session(payload: ChatSessionCreate, current_user: CurrentUser, db: DbSession) -> ChatSession:
    knowledge_base = get_user_knowledge_base(db, current_user.id, payload.knowledge_base_id)
    if not knowledge_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    session = ChatSession(
        user_id=current_user.id,
        knowledge_base_id=knowledge_base.id,
        title=payload.title or "新问答会话",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/sessions", response_model=list[ChatSessionRead])
def list_sessions(
    current_user: CurrentUser,
    db: DbSession,
    knowledge_base_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[ChatSession]:
    stmt = select(ChatSession).where(ChatSession.user_id == current_user.id)
    if knowledge_base_id is not None:
        stmt = stmt.where(ChatSession.knowledge_base_id == knowledge_base_id)
    stmt = stmt.order_by(ChatSession.updated_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
def get_session(session_id: int, current_user: CurrentUser, db: DbSession) -> ChatSession:
    stmt = (
        select(ChatSession)
        .where(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
        .options(selectinload(ChatSession.messages))
    )
    session = db.scalar(stmt)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="问答会话不存在")
    return session


@router.post("/sessions/{session_id}/messages", response_model=ChatAskResponse)
def ask_question(session_id: int, payload: ChatAskRequest, current_user: CurrentUser, db: DbSession) -> ChatAskResponse:
    session = db.scalar(select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == current_user.id))
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="问答会话不存在")
    result = answer_question(db, session, current_user.id, payload.question, payload.top_k, payload.metadata_filter)
    return ChatAskResponse(session_id=session.id, **result)


@router.post("/sessions/{session_id}/messages/stream")
def stream_question(session_id: int, payload: ChatAskRequest, current_user: CurrentUser, db: DbSession) -> StreamingResponse:
    session = db.scalar(select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == current_user.id))
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="问答会话不存在")
    return StreamingResponse(
        stream_answer_question(db, session, current_user.id, payload.question, payload.top_k, payload.metadata_filter),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, current_user: CurrentUser, db: DbSession) -> None:
    session = db.scalar(select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == current_user.id))
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="问答会话不存在")
    db.delete(session)
    db.commit()
