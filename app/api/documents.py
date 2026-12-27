import hashlib
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.errors import DocumentNotFound, DuplicateDocument
from app.models import Chunk, Document, DocumentStatus
from app.schemas import DocumentListItem, DocumentOut
from app.storage import LocalStorage
from app.celery_tasks import process_document
from app.uploads import detect_extension, read_upload

router = APIRouter(prefix="/documents", tags=["documents"])

storage = LocalStorage(settings.storage_dir)


async def find_by_hash(session: AsyncSession, content_hash: str) -> Document | None:
    return await session.scalar(select(Document).where(Document.content_hash == content_hash))


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=DocumentOut)
async def upload_document(
    file: UploadFile,
    session: Annotated[AsyncSession, Depends(get_session)],
    description: str | None = None,
) -> Document:
    filename = file.filename or "sin_nombre"
    content = await read_upload(file, settings.max_upload_mb)
    extension = detect_extension(content, filename)
    content_hash = hashlib.sha256(content).hexdigest()

    key = f"{content_hash}.{extension}"

    if existing := await find_by_hash(session, content_hash):
        if existing.status != DocumentStatus.FAILED:
            raise DuplicateDocument(existing.id)
        # Ya lo teníamos, pero falló. Si lo vuelve a subir es que le interesa:
        # lo reintentamos. Guardamos los bytes otra vez por si el fallo fue que
        # el archivo no estaba en disco (misma clave = lo sobrescribe, sin duplicar).
        await run_in_threadpool(storage.save, key, content)
        existing.status = DocumentStatus.PENDING
        existing.error = None
        await session.commit()
        # updated_at lo calcula la BD al hacer UPDATE: hay que volver a leerlo.
        await session.refresh(existing)
        await enqueue(existing)
        return existing

    # Escribir en disco bloquea: lo hace otro hilo para no parar el event loop.
    await run_in_threadpool(storage.save, key, content)

    document = Document(filename=filename, description=description, content_hash=content_hash)
    session.add(document)
    try:
        await session.commit()
    except IntegrityError:
        # Otra petición subió el mismo archivo a la vez y ganó: la restricción
        # UNIQUE de la BD es la que de verdad lo impide. Su archivo es idéntico
        # al nuestro (mismo hash = misma ruta), así que no borramos nada.
        await session.rollback()
        raise DuplicateDocument((await find_by_hash(session, content_hash)).id)
    except Exception:
        # Cualquier otro fallo: borramos el archivo para no dejarlo huérfano.
        await run_in_threadpool(storage.delete, key)
        raise

    await enqueue(document)
    return document


async def enqueue(document: Document) -> None:
    """Manda el documento a la cola de Celery para que el worker lo procese."""
    # Encolar es una llamada de red a Redis (bloqueante): va a otro hilo.
    # Si Redis no responde, no fallamos: el documento queda en pending y la
    # tarea periódica de rescate lo encolará más tarde.
    try:
        await run_in_threadpool(process_document.delay, str(document.id))
    except Exception:
        pass

@router.get("", response_model=list[DocumentListItem])
async def list_documents(
    session: Annotated[AsyncSession, Depends(get_session)],
    # ge/le: FastAPI rechaza con 422 cualquier valor fuera de 1..100.
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[DocumentListItem]:
    chunks_total = func.count(Chunk.id).label("chunks_total")
    chunks_done = func.count(Chunk.embedding).label("chunks_done") 

    result = await session.execute(
        select(Document, chunks_total, chunks_done)
        # LEFT JOIN
        .outerjoin(Chunk, Chunk.document_id == Document.id)
        .group_by(Document.id)
        .order_by(Document.created_at.desc(), Document.id.desc())
        .limit(limit)
    )

    return [
        DocumentListItem(
            **DocumentOut.model_validate(row.Document).model_dump(),
            chunks_total=row.chunks_total,
            chunks_done=row.chunks_done,
        )
        for row in result.all()
    ]

@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Document:
    document = await session.get(Document, document_id)
    if document is None:
        raise DocumentNotFound()
    return document
