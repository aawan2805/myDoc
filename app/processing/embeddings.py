import math

import httpx

from app.config import settings
from app.models import EMBEDDING_DIM


class OllamaEmbedder:
    """Genera embeddings con un modelo local de Ollama (nada sale de tu ordenador).

    Si algún día cambias de proveedor, crea otra clase con los mismos métodos
    y el resto del código no cambia.
    """

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def embed_documents(self, texts: list[str], title: str = "none") -> list[list[float]]:
        # EmbeddingGemma rinde mejor con este formato para los documentos,
        # y con "task: search result | query: ..." para las preguntas.
        return self._embed([f"title: {title} | text: {text}" for text in texts])

    def embed_query(self, question: str) -> list[float]:
        return self._embed([f"task: search result | query: {question}"])[0]

    def _embed(self, inputs: list[str]) -> list[list[float]]:
        response = httpx.post(
            f"{self.base_url}/api/embed",
            json={"model": self.model, "input": inputs},
            timeout=120,  # el primer uso carga el modelo en memoria y tarda
        )
        response.raise_for_status()
        vectors = response.json()["embeddings"]
        for vector in vectors:
            if len(vector) != EMBEDDING_DIM:
                raise ValueError(
                    f"El modelo {self.model} devuelve {len(vector)} dimensiones, "
                    f"pero la tabla espera {EMBEDDING_DIM}."
                )
        return [normalize(vector) for vector in vectors]


def normalize(vector: list[float]) -> list[float]:
    # Que el vector mida 1: así la distancia coseno es fiable.
    norm = math.sqrt(sum(x * x for x in vector))
    return [x / norm for x in vector]


def get_embedder() -> OllamaEmbedder:
    return OllamaEmbedder(settings.ollama_url, settings.embedding_model)
