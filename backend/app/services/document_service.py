from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.document import Document, DocumentChunk
from app.models.knowledge_base import KnowledgeBase
from app.parsers.txt_parser import TxtParser
from app.services.llm_service import llm_service
from app.services.vector_store import vector_store_service
from app.utils.file import get_file_extension, remove_file_if_exists, safe_upload_path, save_upload_file


SUPPORTED_FILE_TYPES = {"txt"}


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
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MVP 阶段仅支持上传 TXT 文件")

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

        splitter = RecursiveCharacterTextSplitter(chunk_size=settings.rag_chunk_size, chunk_overlap=settings.rag_chunk_overlap)
        chunks = splitter.split_text(text)
        if not chunks:
            raise ValueError("文档切分结果为空")

        embeddings = llm_service.embed_texts(chunks)
        if len(embeddings) != len(chunks):
            raise ValueError("Embedding 返回数量与 chunk 数量不一致")

        vector_ids = [f"doc-{document.id}-chunk-{index}" for index in range(len(chunks))]
        metadatas = [
            {
                "user_id": document.user_id,
                "knowledge_base_id": document.knowledge_base_id,
                "document_id": document.id,
                "filename": document.filename,
                "chunk_index": index,
            }
            for index in range(len(chunks))
        ]
        vector_store_service.add_chunks(vector_ids, embeddings, chunks, metadatas)

        db.add_all(
            DocumentChunk(
                user_id=document.user_id,
                knowledge_base_id=document.knowledge_base_id,
                document_id=document.id,
                chunk_index=index,
                content=content,
                vector_id=vector_ids[index],
            )
            for index, content in enumerate(chunks)
        )
        document.status = "success"
        document.chunk_count = len(chunks)
        document.error_message = None
        db.commit()
        db.refresh(document)
        return document
    except Exception as exc:
        if vector_ids:
            vector_store_service.delete_ids(vector_ids)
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
