import codecs
import hashlib
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.models import Document
from app.schemas import DocumentOut
from app.storage import LocalStorage

router = APIRouter(prefix="/documents", tags=["documents"])

storage = LocalStorage(settings.storage_dir)

READ_CHUNK_SIZE = 1024 * 1024  # leemos el archivo de 1 MB en 1 MB


async def inspect_upload(file: UploadFile) -> tuple[str, str]:
    """Lee el archivo por trozos y devuelve (hash SHA-256, extensión real).

    Comprueba el tamaño mientras lee, y el tipo mirando el contenido,
    no el nombre ni la cabecera Content-Type (las dos las controla el cliente).
    """
    max_bytes = settings.max_upload_mb * 1024 * 1024
    hasher = hashlib.sha256()
    size = 0
    first_bytes = b""
    utf8 = codecs.getincrementaldecoder("utf-8")()
    is_text = True

    while chunk := await file.read(READ_CHUNK_SIZE):
        size += len(chunk)
        if size > max_bytes:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE,
                f"El archivo supera el límite de {settings.max_upload_mb} MB.",
            )
        if not first_bytes:
            first_bytes = chunk[:5]
        hasher.update(chunk)
        if is_text:
            try:
                utf8.decode(chunk)
            except UnicodeDecodeError:
                is_text = False

    if size == 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El archivo está vacío.")

    if is_text:
        try:
            utf8.decode(b"", final=True)  # ¿el archivo termina a mitad de un carácter?
        except UnicodeDecodeError:
            is_text = False

    if first_bytes == b"%PDF-":  # los "magic bytes" de todo PDF
        extension = "pdf"
    elif is_text:
        # Aquí el nombre sí vale: solo decide entre dos tipos de texto igual de inofensivos.
        extension = "md" if (file.filename or "").lower().endswith(".md") else "txt"
    else:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Solo se aceptan PDF, TXT y MD.",
        )

    await file.seek(0)  # volvemos al principio para poder guardarlo
    return hasher.hexdigest(), extension


def duplicate_error(document_id: UUID) -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT,
        {"message": "Este documento ya se había subido.", "document_id": str(document_id)},
    )


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=DocumentOut)
async def upload_document(
    file: UploadFile,
    session: Annotated[AsyncSession, Depends(get_session)],
    description: str | None = None,
) -> Document:
    content_hash, extension = await inspect_upload(file)

    existing = await session.scalar(select(Document).where(Document.content_hash == content_hash))
    if existing:
        raise duplicate_error(existing.id)

    # Escribir en disco es bloqueante: lo mandamos a un hilo aparte
    # para no parar el event loop mientras tanto.
    await run_in_threadpool(storage.save, f"{content_hash}.{extension}", file.file)

    document = Document(
        filename=file.filename or f"sin_nombre.{extension}",
        description=description,
        content_hash=content_hash,
    )
    session.add(document)
    try:
        await session.commit()
    except IntegrityError:
        # Dos subidas del mismo archivo a la vez: las dos pasan el SELECT de
        # arriba, pero la restricción UNIQUE de la BD solo deja ganar a una.
        await session.rollback()
        existing = await session.scalar(
            select(Document).where(Document.content_hash == content_hash)
        )
        raise duplicate_error(existing.id)

    # TODO (siguiente paso): mandar el documento a procesar (chunking + embeddings).
    return document


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Document:
    document = await session.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Documento no encontrado.")
    return document
