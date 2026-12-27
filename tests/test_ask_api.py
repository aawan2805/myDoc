"""Tests de /ask, con Ollama sustituido por falsos (ver conftest.py)."""

import httpx
import pytest

from app.api import ask as ask_module
from app.config import settings
from app.models import DocumentStatus

from .conftest import unit_vector
from .factories import add_document

pytestmark = pytest.mark.anyio

PARECIDO = unit_vector(0)  # el mismo vector que la pregunta falsa: distancia 0
DISTINTO = unit_vector(1)  # perpendicular: distancia 1, por encima del umbral


async def ask(client, question: str = "¿Dónde vivo?"):
    return await client.post("/ask", json={"question": question})


async def test_responde_con_sus_fuentes(client, session_maker, fake_ollama):
    document = await add_document(
        session_maker, "empadronamiento.pdf", chunks=[("Domicilio: Calle Falsa 123", PARECIDO)]
    )

    response = await ask(client)

    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "¿Dónde vivo?"
    assert body["answer"] == "Respuesta de prueba."
    [source] = body["sources"]
    assert source["document"]["id"] == str(document.id)
    [chunk] = source["chunks"]
    assert chunk["content"] == "Domicilio: Calle Falsa 123"
    assert chunk["distance"] == pytest.approx(0.0)
    # Al LLM le llega la pregunta del usuario.
    [(question, _chunks)] = fake_ollama.calls
    assert question == "¿Dónde vivo?"


async def test_sin_chunks_parecidos_no_llama_al_llm(client, session_maker, fake_ollama):
    await add_document(session_maker, chunks=[("Receta de paella", DISTINTO)])

    response = await ask(client)

    assert response.status_code == 200
    assert response.json()["answer"] == settings.llm_no_data_found_message
    assert response.json()["sources"] == []
    assert fake_ollama.calls == []  # nos ahorramos la llamada a Ollama


async def test_ignora_documentos_que_no_estan_ready(client, session_maker, fake_ollama):
    await add_document(
        session_maker, "a_medias.pdf", status=DocumentStatus.PROCESSING, chunks=[("secreto", PARECIDO)]
    )

    response = await ask(client)

    assert response.json()["sources"] == []
    assert fake_ollama.calls == []


async def test_agrupa_los_chunks_por_documento(client, session_maker):
    await add_document(session_maker, "a.pdf", chunks=[("a1", PARECIDO), ("a2", PARECIDO)])
    await add_document(session_maker, "b.pdf", chunks=[("b1", PARECIDO)])

    response = await ask(client)

    sources = {s["document"]["filename"]: len(s["chunks"]) for s in response.json()["sources"]}
    assert sources == {"a.pdf": 2, "b.pdf": 1}


async def test_sin_pregunta_da_422(client):
    response = await client.post("/ask", json={})

    assert response.status_code == 422


async def test_ollama_apagado_da_503(client, monkeypatch):
    class OllamaApagado:
        def embed_query(self, question: str):
            raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(ask_module, "get_embedder", OllamaApagado)

    response = await ask(client)

    assert response.status_code == 503
