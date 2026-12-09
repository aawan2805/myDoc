def split_into_chunks(text: str) -> list[str]:
    """Parte el texto en chunks para generar sus embeddings.

    TODO (abdu2805): esta función la escribes tú. Tiene que:
    - Dar chunks pequeños y de un solo tema (unos pocos cientos de tokens).
    - Resolver un párrafo enorme (más grande que el tamaño de chunk).
    - Resolver un párrafo diminuto, como "Artículo 5".
    - Solapar chunks consecutivos para no cortar una idea por la mitad.
    - Ser determinista: el mismo texto debe dar siempre los mismos chunks,
      porque el checkpoint de la tarea depende de ello.
    """
    raise NotImplementedError("Falta implementar split_into_chunks")
