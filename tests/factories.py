"""Atajos para meter datos de prueba directamente en la BD."""

import hashlib
from datetime import datetime, timedelta, timezone

from app.models import Chunk, Document, DocumentStatus


async def add_document(
    session_maker,
    filename: str = "doc.txt",
    status: DocumentStatus = DocumentStatus.READY,
    content: bytes | None = None,
    minutes_ago: int = 0,
    chunks: list[tuple[str, list[float] | None]] = (),
    error: str | None = None,
) -> Document:
    """Crea un documento con sus chunks. Cada chunk es (texto, vector o None)."""
    content = content if content is not None else filename.encode()
    async with session_maker() as session:
        document = Document(
            filename=filename,
            content_hash=hashlib.sha256(content).hexdigest(),
            status=status,
            error=error,
            created_at=datetime.now(timezone.utc) - timedelta(minutes=minutes_ago),
        )
        session.add(document)
        await session.flush()
        for index, (text, vector) in enumerate(chunks):
            session.add(
                Chunk(document_id=document.id, chunk_index=index, content=text, page=1, embedding=vector)
            )
        await session.commit()
        return document
