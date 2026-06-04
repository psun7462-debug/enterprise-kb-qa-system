from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    knowledge_base_id: int
    filename: str
    file_type: str
    status: str
    error_message: str | None
    chunk_count: int
    created_at: datetime
    updated_at: datetime


class DocumentChunkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    knowledge_base_id: int
    document_id: int
    chunk_index: int
    content: str
    vector_id: str
    created_at: datetime

