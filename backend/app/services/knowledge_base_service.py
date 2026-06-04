import shutil

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.document import DocumentChunk
from app.models.knowledge_base import KnowledgeBase
from app.services.vector_store import vector_store_service


def get_user_knowledge_base(db: Session, user_id: int, knowledge_base_id: int) -> KnowledgeBase | None:
    stmt = select(KnowledgeBase).where(KnowledgeBase.id == knowledge_base_id, KnowledgeBase.user_id == user_id)
    return db.scalar(stmt)


def delete_knowledge_base_with_vectors(db: Session, knowledge_base: KnowledgeBase) -> None:
    chunk_rows = db.scalars(
        select(DocumentChunk).where(
            DocumentChunk.user_id == knowledge_base.user_id,
            DocumentChunk.knowledge_base_id == knowledge_base.id,
        )
    ).all()
    vector_store_service.delete_ids([chunk.vector_id for chunk in chunk_rows])
    upload_dir = settings.upload_path / str(knowledge_base.user_id) / str(knowledge_base.id)
    if upload_dir.exists() and upload_dir.is_dir():
        shutil.rmtree(upload_dir)
    db.delete(knowledge_base)
    db.commit()
