from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None


class KnowledgeBaseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None


class KnowledgeBaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime


class SuggestedQuestion(BaseModel):
    question: str
    source_document: str | None = None
    source_preview: str | None = None


class SuggestedQuestionsResponse(BaseModel):
    knowledge_base_id: int
    suggestions: list[SuggestedQuestion]
