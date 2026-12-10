import io

from pypdf import PdfReader


def extract_text(content: bytes, extension: str) -> str:
    """Devuelve el texto plano de un PDF, TXT o MD."""
    if extension == "pdf":
        reader = PdfReader(io.BytesIO(content))
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        text = content.decode("utf-8")

    if not text.strip():
        # Típico de un PDF escaneado: son imágenes, no hay texto que extraer.
        raise ValueError("El documento no contiene texto (¿es un PDF escaneado?).")
    return text
