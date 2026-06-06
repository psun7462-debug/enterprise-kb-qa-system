from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.document import Document, DocumentChunk
from app.models.knowledge_base import KnowledgeBase
from app.parsers.txt_parser import TxtParser
from app.services.chunking import split_text_semantically
from app.services.llm_service import llm_service
from app.services.vector_store import vector_store_service
from app.utils.file import get_file_extension, remove_file_if_exists, safe_upload_path, save_upload_file


SUPPORTED_FILE_TYPES = {"txt", "md", "markdown", "csv", "tsv", "json", "log"}


def get_document_for_user(db: Session, user_id: int, document_id: int) -> Document | None:
    return db.scalar(select(Document).where(Document.id == document_id, Document.user_id == user_id))


def get_documents_for_knowledge_base(db: Session, user_id: int, knowledge_base_id: int, limit: int = 50, offset: int = 0) -> list[Document]:
    stmt = (
        select(Document)
        .where(Document.user_id == user_id, Document.knowledge_base_id == knowledge_base_id)
        .order_by(Document.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def create_uploaded_document(db: Session, user_id: int, knowledge_base: KnowledgeBase, upload_file: UploadFile) -> Document:
    extension = get_file_extension(upload_file.filename or "")
    if extension not in SUPPORTED_FILE_TYPES:
        supported = "、".join(sorted(SUPPORTED_FILE_TYPES))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"当前仅支持上传纯文本文件：{supported}")

    destination = safe_upload_path(user_id, knowledge_base.id, upload_file.filename or "document.txt")
    save_upload_file(upload_file, destination)

    document = Document(
        user_id=user_id,
        knowledge_base_id=knowledge_base.id,
        filename=upload_file.filename or destination.name,
        file_type=extension,
        file_path=str(destination),
        status="processing",
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def process_document(document_id: int) -> None:
    db = SessionLocal()
    try:
        document = db.get(Document, document_id)
        if not document:
            return
        _process_document(db, document)
    finally:
        db.close()


def upload_and_process_txt(db: Session, user_id: int, knowledge_base: KnowledgeBase, upload_file: UploadFile) -> Document:
    document = create_uploaded_document(db, user_id, knowledge_base, upload_file)
    return _process_document(db, document)


def _process_document(db: Session, document: Document) -> Document:
    vector_ids: list[str] = []
    try:
        text = TxtParser().parse(Path(document.file_path)).strip()
        if not text:
            raise ValueError("文档内容为空")

        chunks = split_text_semantically(
            text,
            parent_size=settings.rag_parent_chunk_size,
            child_size=settings.rag_child_chunk_size,
            overlap_ratio=settings.rag_chunk_overlap_ratio,
        )
        if not chunks:
            raise ValueError("文档切分结果为空")

        retrieval_texts = [chunk.child_content for chunk in chunks]
        embeddings = llm_service.embed_texts(retrieval_texts)
        if len(embeddings) != len(chunks):
            raise ValueError("Embedding 返回数量与 chunk 数量不一致")

        vector_ids = [f"doc-{document.id}-chunk-{index}" for index in range(len(chunks))]
        created_at_ts = document.created_at.timestamp() if document.created_at else 0.0
        updated_at_ts = document.updated_at.timestamp() if document.updated_at else created_at_ts
        metadatas = [
            {
                "user_id": document.user_id,
                "knowledge_base_id": document.knowledge_base_id,
                "document_id": document.id,
                "filename": document.filename,
                "file_type": document.file_type,
                "chunk_index": index,
                "parent_index": chunk.parent_index,
                "child_index": chunk.child_index,
                "section_title": chunk.section_title,
                "parent_content": chunk.parent_content,
                "child_content": chunk.child_content,
                "created_at_ts": created_at_ts,
                "updated_at_ts": updated_at_ts,
            }
            for index, chunk in enumerate(chunks)
        ]
        vector_store_service.add_chunks(vector_ids, embeddings, retrieval_texts, metadatas)

        db.add_all(
            DocumentChunk(
                user_id=document.user_id,
                knowledge_base_id=document.knowledge_base_id,
                document_id=document.id,
                chunk_index=index,
                content=chunk.child_content,
                vector_id=vector_ids[index],
            )
            for index, chunk in enumerate(chunks)
        )
        document.status = "success"
        document.chunk_count = len(chunks)
        document.error_message = None
        db.commit()
        db.refresh(document)
        return document
    except Exception as exc:
        if vector_ids:
            try:
                vector_store_service.delete_ids(vector_ids)
            except Exception:
                pass
        document.status = "failed"
        document.error_message = str(exc)
        document.chunk_count = 0
        db.commit()
        db.refresh(document)
        return document


def delete_document_with_vectors(db: Session, document: Document) -> None:
    chunks = list(document.chunks)
    vector_store_service.delete_ids([chunk.vector_id for chunk in chunks])
    remove_file_if_exists(document.file_path)
    db.delete(document)
    db.commit()
