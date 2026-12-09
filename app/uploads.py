from fastapi import HTTPException, UploadFile, status

READ_CHUNK_SIZE = 1024 * 1024  # 1 MB


async def read_upload(file: UploadFile, max_mb: int) -> bytes:
    """Lee el archivo por trozos y corta en cuanto supera el límite."""
    max_bytes = max_mb * 1024 * 1024
    content = bytearray()
    while chunk := await file.read(READ_CHUNK_SIZE):
        content += chunk
        if len(content) > max_bytes:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE, f"El archivo supera el límite de {max_mb} MB."
            )
    if not content:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El archivo está vacío.")
    return bytes(content)


def detect_extension(content: bytes, filename: str) -> str:
    """Decide el tipo mirando el contenido, no el nombre ni el Content-Type."""
    if content.startswith(b"%PDF-"):  # los "magic bytes" de todo PDF
        return "pdf"
    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Solo se aceptan PDF, TXT y MD."
        )
    # Es texto: aquí el nombre solo decide entre dos tipos igual de inofensivos.
    return "md" if filename.lower().endswith(".md") else "txt"
