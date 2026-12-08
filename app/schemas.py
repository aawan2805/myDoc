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
