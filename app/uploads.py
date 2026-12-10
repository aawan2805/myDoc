from pathlib import Path

from fastapi import UploadFile

from app.errors import EmptyFile, FileTooLarge, UnsupportedFile

READ_CHUNK_SIZE = 1024 * 1024  # 1 MB
ALLOWED_EXTENSIONS = ("pdf", "txt", "md")


async def read_upload(file: UploadFile, max_mb: int) -> bytes:
    """Lee el archivo por trozos y corta en cuanto supera el límite."""
    max_bytes = max_mb * 1024 * 1024
    content = bytearray()
    while chunk := await file.read(READ_CHUNK_SIZE):
        content += chunk
        if len(content) > max_bytes:
            raise FileTooLarge(max_mb)
    if not content:
        raise EmptyFile()
    return bytes(content)


def detect_extension(content: bytes, filename: str) -> str:
    """Valida la extensión del nombre y comprueba que el contenido coincide con ella.

    La extensión la elige el usuario, así que no basta: también miramos los bytes.
    """
    extension = Path(filename).suffix.lower().removeprefix(".")
    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedFile(f"Solo se aceptan: {', '.join(ALLOWED_EXTENSIONS)}.")

    if extension == "pdf":
        if not content.startswith(b"%PDF-"):  # los "magic bytes" de todo PDF
            raise UnsupportedFile("El archivo no es un PDF válido.")
        return extension

    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        raise UnsupportedFile("El archivo no es texto UTF-8.")
    return extension
