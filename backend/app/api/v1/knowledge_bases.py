from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession
from app.models.knowledge_base import KnowledgeBase
from app.schemas.knowledge_base import (
    KnowledgeBaseCreate,
    KnowledgeBaseRead,
    KnowledgeBaseUpdate,
    SuggestedQuestionsResponse,
)
from app.services.knowledge_base_service import delete_knowledge_base_with_vectors, get_user_knowledge_base
from app.services.question_suggestion_service import suggest_questions_for_knowledge_base

router = APIRouter()


@router.get("", response_model=list[KnowledgeBaseRead])
def list_knowledge_bases(
    current_user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[KnowledgeBase]:
    stmt = (
        select(KnowledgeBase)
        .where(KnowledgeBase.user_id == current_user.id)
        .order_by(KnowledgeBase.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


@router.post("", response_model=KnowledgeBaseRead, status_code=status.HTTP_201_CREATED)
def create_knowledge_base(payload: KnowledgeBaseCreate, current_user: CurrentUser, db: DbSession) -> KnowledgeBase:
    knowledge_base = KnowledgeBase(user_id=current_user.id, name=payload.name, description=payload.description)
    db.add(knowledge_base)
    db.commit()
    db.refresh(knowledge_base)
    return knowledge_base


@router.get("/{knowledge_base_id}", response_model=KnowledgeBaseRead)
def get_knowledge_base(knowledge_base_id: int, current_user: CurrentUser, db: DbSession) -> KnowledgeBase:
    knowledge_base = get_user_knowledge_base(db, current_user.id, knowledge_base_id)
    if not knowledge_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    return knowledge_base


@router.get("/{knowledge_base_id}/suggested-questions", response_model=SuggestedQuestionsResponse)
def get_suggested_questions(
    knowledge_base_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> SuggestedQuestionsResponse:
    knowledge_base = get_user_knowledge_base(db, current_user.id, knowledge_base_id)
    if not knowledge_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    suggestions = suggest_questions_for_knowledge_base(db, current_user.id, knowledge_base_id)
    return SuggestedQuestionsResponse(knowledge_base_id=knowledge_base_id, suggestions=suggestions)


@router.put("/{knowledge_base_id}", response_model=KnowledgeBaseRead)
def update_knowledge_base(
    knowledge_base_id: int,
    payload: KnowledgeBaseUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> KnowledgeBase:
    knowledge_base = get_user_knowledge_base(db, current_user.id, knowledge_base_id)
    if not knowledge_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates:
        knowledge_base.name = updates["name"]
    if "description" in updates:
        knowledge_base.description = updates["description"]
    db.commit()
    db.refresh(knowledge_base)
    return knowledge_base


@router.delete("/{knowledge_base_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_knowledge_base(knowledge_base_id: int, current_user: CurrentUser, db: DbSession) -> None:
    knowledge_base = get_user_knowledge_base(db, current_user.id, knowledge_base_id)
    if not knowledge_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    delete_knowledge_base_with_vectors(db, knowledge_base)
