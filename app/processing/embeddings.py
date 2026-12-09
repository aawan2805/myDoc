import math

from google import genai
from google.genai import types

from app.config import settings
from app.models import EMBEDDING_DIM


class GeminiEmbedder:
    """Genera embeddings con la API de Gemini.

    Si algún día cambias de proveedor, crea otra clase con el mismo método
    `embed_documents` y el resto del código no cambia.
    """

    def __init__(self, api_key: str, model: str) -> None:
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        response = self.client.models.embed_content(
            model=self.model,
            contents=texts,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",  # las preguntas usarán RETRIEVAL_QUERY
                output_dimensionality=EMBEDDING_DIM,
            ),
        )
        return [normalize(e.values) for e in response.embeddings]


def normalize(vector: list[float]) -> list[float]:
    # Con menos de 3072 dimensiones, Google recomienda normalizar el vector
    # (que mida 1) para que las comparaciones por coseno sean correctas.
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector]


def get_embedder() -> GeminiEmbedder:
    return GeminiEmbedder(settings.gemini_api_key, settings.embedding_model)
