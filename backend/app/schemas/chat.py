from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Citation(BaseModel):
    document_id: int
    document_name: str
    chunk_index: int
    content: str
    score: float


class RetrievedChunk(Citation):
    vector_id: str


class ChatSessionCreate(BaseModel):
    knowledge_base_id: int
    title: str | None = Field(default=None, max_length=120)


class ChatAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    top_k: int | None = Field(default=None, ge=1, le=10)


class ChatMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    user_id: int
    role: str
    content: str
    citations_json: list[dict] | None
    created_at: datetime


class ChatSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    knowledge_base_id: int
    title: str
    created_at: datetime
    updated_at: datetime


class ChatSessionDetail(ChatSessionRead):
    messages: list[ChatMessageRead] = Field(default_factory=list)


class ChatAskResponse(BaseModel):
    session_id: int
    answer: str
    citations: list[Citation]
    retrieved_chunks: list[RetrievedChunk]
