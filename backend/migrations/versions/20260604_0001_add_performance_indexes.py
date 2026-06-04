"""add performance indexes

Revision ID: 20260604_0001
Revises:
Create Date: 2026-06-04 00:01:00.000000
"""

from alembic import op


revision = "20260604_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_chat_sessions_user_kb_updated", "chat_sessions", ["user_id", "knowledge_base_id", "updated_at"])
    op.create_index("ix_chat_sessions_user_updated", "chat_sessions", ["user_id", "updated_at"])
    op.create_index("ix_chat_messages_session_created", "chat_messages", ["session_id", "created_at"])
    op.create_index("ix_documents_user_kb_created", "documents", ["user_id", "knowledge_base_id", "created_at"])
    op.create_index("ix_document_chunks_doc_chunk_index", "document_chunks", ["document_id", "chunk_index"])
    op.create_index("ix_document_chunks_user_kb_doc", "document_chunks", ["user_id", "knowledge_base_id", "document_id"])
    op.create_index("ix_knowledge_bases_user_created", "knowledge_bases", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_knowledge_bases_user_created", table_name="knowledge_bases")
    op.drop_index("ix_document_chunks_user_kb_doc", table_name="document_chunks")
    op.drop_index("ix_document_chunks_doc_chunk_index", table_name="document_chunks")
    op.drop_index("ix_documents_user_kb_created", table_name="documents")
    op.drop_index("ix_chat_messages_session_created", table_name="chat_messages")
    op.drop_index("ix_chat_sessions_user_updated", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_user_kb_updated", table_name="chat_sessions")
