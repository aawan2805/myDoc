from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models import DocumentStatus

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # lee de un objeto SQLAlchemy

    id: UUID
    filename: str
    description: str | None
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime
    error: str | None


class ChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=False)  # lee de un objeto SQLAlchemy

    id: UUID
    chunk_index: int
    content: str
    page: int | None
    distance: float | None  # solo se rellena al buscar


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # lee de un objeto SQLAlchemy

    document: DocumentOut
    chunks: list[ChunkOut]


class AskOut(BaseModel):
    question: str
    answer: str
    answer_at: datetime
    sources: list[SourceOut]


class DocumentListItem(DocumentOut):
    chunks_total: int
    chunks_done: int
    
