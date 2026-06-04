from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession
from app.models.document import DocumentChunk
from app.schemas.document import DocumentChunkRead, DocumentRead
from app.services.document_service import (
    create_uploaded_document,
    delete_document_with_vectors,
    get_document_for_user,
    get_documents_for_knowledge_base,
    process_document,
)
from app.services.knowledge_base_service import get_user_knowledge_base

router = APIRouter()


@router.post("/knowledge-bases/{knowledge_base_id}/documents", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
def upload_document(
    knowledge_base_id: int,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    db: DbSession,
    file: UploadFile = File(...),
) -> DocumentRead:
    knowledge_base = get_user_knowledge_base(db, current_user.id, knowledge_base_id)
    if not knowledge_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    document = create_uploaded_document(db, current_user.id, knowledge_base, file)
    background_tasks.add_task(process_document, document.id)
    return document


@router.get("/knowledge-bases/{knowledge_base_id}/documents", response_model=list[DocumentRead])
def list_documents(
    knowledge_base_id: int,
    current_user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    knowledge_base = get_user_knowledge_base(db, current_user.id, knowledge_base_id)
    if not knowledge_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识库不存在")
    return get_documents_for_knowledge_base(db, current_user.id, knowledge_base_id, limit, offset)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, current_user: CurrentUser, db: DbSession) -> None:
    document = get_document_for_user(db, current_user.id, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")
    delete_document_with_vectors(db, document)


@router.get("/documents/{document_id}/chunks", response_model=list[DocumentChunkRead])
def list_document_chunks(
    document_id: int,
    current_user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> list[DocumentChunk]:
    document = get_document_for_user(db, current_user.id, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")
    stmt = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())
