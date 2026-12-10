from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.config import settings
from app.db import SyncSessionLocal
from app.models import Chunk, Document, DocumentStatus
from app.processing.chunking import split_into_chunks
from app.processing.embeddings import get_embedder
from app.processing.extract import extract_text
from app.storage import LocalStorage
from app.worker import celery_app

storage = LocalStorage(settings.storage_dir)


def now() -> datetime:
    return datetime.now(timezone.utc)


@celery_app.task
def process_document(document_id: str) -> None:
    """Trocea el documento y genera sus embeddings.

    Se puede ejecutar varias veces sin problema (es idempotente): si se reintenta
    después de un fallo, continúa donde se quedó.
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
        except Exception as error:
            session.rollback()
            document.status = DocumentStatus.FAILED
            document.error = str(error)[:1000]
            session.commit()
            raise

        document.status = DocumentStatus.READY
        document.embedding_model = settings.embedding_model
        session.commit()


def save_chunks(session, document: Document) -> None:
    """Paso 1: leer el archivo, trocearlo y guardar los chunks (todavía sin vector)."""
    if document.chunks:
        # Ya se trocearon en un intento anterior. Como el chunking siempre da
        # el mismo resultado para el mismo texto, no hace falta repetirlo.
        return

    extension = Path(document.filename).suffix.lower().removeprefix(".")
    content = storage.read(f"{document.content_hash}.{extension}")
    text = extract_text(content, extension)

    for index, piece in enumerate(split_into_chunks(text)):
        session.add(Chunk(document_id=document.id, chunk_index=index, content=piece))
    session.commit()


def embed_pending_chunks(session, document: Document) -> None:
    """Paso 2: generar el vector de cada chunk que aún no lo tenga.

    Va por lotes y guarda después de cada lote. Si el worker muere a mitad,
    los lotes ya guardados no se repiten: eso es el "checkpoint".
    """
    session.refresh(document)  # recarga document.chunks con los recién creados
    pending = [chunk for chunk in document.chunks if chunk.embedding is None]
    pending.sort(key=lambda chunk: chunk.chunk_index)

    embedder = get_embedder()
    title = Path(document.filename).stem
    batch_size = settings.embedding_batch_size

    for start in range(0, len(pending), batch_size):
        batch = pending[start : start + batch_size]

        texts = [chunk.content for chunk in batch]
        vectors = embedder.embed_documents(texts, title=title)

        for chunk, vector in zip(batch, vectors):
            chunk.embedding = vector

        # "Sigo vivo": así el rescate no confunde este documento con uno atascado.
        document.updated_at = now()
        session.commit()


@celery_app.task
def rescue_stuck_documents() -> None:
    """Cada pocos minutos: vuelve a encolar los documentos que llevan demasiado
    tiempo en pending o processing sin dar señales de vida."""
    limit = now() - timedelta(minutes=settings.stuck_after_minutes)

    with SyncSessionLocal() as session:
        stuck = session.scalars(
            select(Document).where(
                Document.status.in_([DocumentStatus.PENDING, DocumentStatus.PROCESSING]),
                Document.updated_at < limit,
            )
        ).all()

        for document in stuck:
            document.updated_at = now()  # para no volver a encolarlo en la siguiente pasada
            session.commit()
            process_document.delay(str(document.id))
