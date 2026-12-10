from datetime import timedelta
from itertools import batched
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SyncSessionLocal
from app.models import Chunk, Document, DocumentStatus
from app.processing.chunking import split_into_chunks
from app.processing.embeddings import get_embedder
from app.processing.extract import extract_text
from app.storage import LocalStorage
from app.worker import celery_app

storage = LocalStorage(settings.storage_dir)


@celery_app.task
def process_document(document_id: str) -> None:
    """Trocea el documento y genera sus embeddings. Es idempotente: si se
    ejecuta dos veces, o se reintenta tras morir el worker, retoma donde se quedó.
    """
    with SyncSessionLocal() as session:
        document = session.get(Document, UUID(document_id))
        if document is None or document.status == DocumentStatus.READY:
            return

        document.status = DocumentStatus.PROCESSING
        document.error = None
        session.commit()

        try:
            save_chunks(session, document)
            embed_pending_chunks(session, document)
            document.status = DocumentStatus.READY
            document.embedding_model = settings.embedding_model
            session.commit()
        except Exception as exc:
            session.rollback()
            document.status = DocumentStatus.FAILED
            document.error = str(exc)[:1000]
            session.commit()
            raise


def save_chunks(session: Session, document: Document) -> None:
    """Guarda los chunks que falten. Trocear es barato, así que se rehace siempre."""
    extension = Path(document.filename).suffix.lower().removeprefix(".")
    content = storage.read(f"{document.content_hash}.{extension}")
    pieces = split_into_chunks(extract_text(content, extension))

    existing = {chunk.chunk_index: chunk for chunk in document.chunks}
    for index, text in enumerate(pieces):
        chunk = existing.get(index)
        if chunk is None:
            session.add(Chunk(document_id=document.id, chunk_index=index, content=text))
        elif chunk.content != text:
            # El chunking ha cambiado desde el último intento: el vector ya no vale.
            chunk.content, chunk.embedding = text, None
    for index, chunk in existing.items():
        if index >= len(pieces):
            session.delete(chunk)
    session.commit()


def embed_pending_chunks(session: Session, document: Document) -> None:
    """Checkpoint: solo genera embeddings de los chunks que aún no tienen."""
    pending = session.scalars(
        select(Chunk)
        .where(Chunk.document_id == document.id, Chunk.embedding.is_(None))
        .order_by(Chunk.chunk_index)
    ).all()
    embedder = get_embedder()

    for batch in batched(pending, settings.embedding_batch_size):
        vectors = embedder.embed_documents(
            [chunk.content for chunk in batch], title=Path(document.filename).stem
        )
        for chunk, vector in zip(batch, vectors, strict=True):
            chunk.embedding = vector
        # Heartbeat: "sigo vivo". Así el rescate no lo confunde con uno atascado.
        document.updated_at = func.now()
        session.commit()  # cada lote guardado es un checkpoint


@celery_app.task
def rescue_stuck_documents() -> None:
    """Vuelve a encolar los documentos sin señal de vida desde hace un rato."""
    limit = func.now() - timedelta(minutes=settings.stuck_after_minutes)
    with SyncSessionLocal() as session:
        stuck_ids = session.scalars(
            update(Document)
            .where(
                Document.status.in_([DocumentStatus.PENDING, DocumentStatus.PROCESSING]),
                Document.updated_at < limit,
            )
            .values(updated_at=func.now())  # para no re-encolarlos en la siguiente pasada
            .returning(Document.id)
        ).all()
        session.commit()

    for document_id in stuck_ids:
        process_document.delay(str(document_id))
