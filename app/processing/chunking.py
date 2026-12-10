"""Chunking: partir el texto de un documento en trozos para generar sus embeddings.

Diseño de abdu2805:
- Párrafos pequeños seguidos se juntan en un "cubo" hasta llenar un chunk
  (así "Artículo 5" va junto al texto que lo explica).
- Un párrafo más grande que un chunk se corta respetando frases y palabras.
- Determinista: el mismo texto da siempre los mismos chunks (el checkpoint
  de la tarea depende de ello).
- Solapamiento entre chunks: pendiente, se añadirá si la evaluación lo pide.
"""

CHUNK_SIZE_CHARS = 1500

SEPARATORS = (". ", "\n", ", ", " ")  # mejor fin de frase; si no, línea, coma o espacio


def find_cut(piece: str) -> int:
    """Devuelve la posición donde cortar `piece`: justo después del mejor separador."""
    for sep in SEPARATORS:
        pos = piece.rfind(sep)
        if pos > len(piece) // 2:  # que no deje un trozo ridículo
            return pos + len(sep)
    return len(piece)  # plan B: no hay separador, cortamos en seco


def split_long_paragraph(paragraph: str) -> list[str]:
    """Parte un párrafo más grande que un chunk en trozos que sí caben."""
    chunks = []
    start = 0
    while start < len(paragraph):
        rest = paragraph[start:]
        if len(rest) <= CHUNK_SIZE_CHARS:  # lo que queda cabe entero
            chunks.append(rest.strip())
            break
        piece = rest[:CHUNK_SIZE_CHARS]
        cut = find_cut(piece)
        chunks.append(piece[:cut].strip())
        start += cut  # se avanza exactamente lo que se ha guardado
    return chunks


def split_into_chunks(text: str) -> list[str]:
    """Parte el texto en chunks de como mucho CHUNK_SIZE_CHARS caracteres."""
    chunks = []  # los chunks terminados
    bucket = ""  # el cubo que se está llenando

    for paragraph in text.strip().split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        # 1. ¿Cabe en el cubo? Lo metemos (con una línea en blanco de separación).
        candidate = f"{bucket}\n\n{paragraph}" if bucket else paragraph
        if len(candidate) <= CHUNK_SIZE_CHARS:
            bucket = candidate
            continue

        # 2. No cabe: cerramos el cubo actual y lo guardamos.
        if bucket:
            chunks.append(bucket)

        # 3. Empezamos un cubo nuevo con el párrafo... salvo que él solo
        #    tampoco quepa: entonces lo partimos y el cubo queda vacío.
        if len(paragraph) <= CHUNK_SIZE_CHARS:
            bucket = paragraph
        else:
            chunks.extend(split_long_paragraph(paragraph))
            bucket = ""

    # 4. No olvidar el último cubo.
    if bucket:
        chunks.append(bucket)
    return chunks
