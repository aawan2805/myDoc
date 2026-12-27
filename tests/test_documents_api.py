"""Tests de /documents: subir, listar y reintentar los que fallaron."""

import hashlib

import pytest

from app.models import DocumentStatus

from .conftest import unit_vector
from .factories import add_document

pytestmark = pytest.mark.anyio

V = unit_vector(0)


def upload(client, content: bytes, filename: str = "notas.txt"):
    return client.post("/documents", files={"file": (filename, content)})


# --- Subida -------------------------------------------------------------------


async def test_subir_un_txt_lo_guarda_y_lo_encola(client, enqueued, storage):
    response = await upload(client, b"Domicilio: Calle Falsa 123")

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "pending"
    assert body["filename"] == "notas.txt"
    assert enqueued == [body["id"]]
    content_hash = hashlib.sha256(b"Domicilio: Calle Falsa 123").hexdigest()
    assert storage.read(f"{content_hash}.txt") == b"Domicilio: Calle Falsa 123"


async def test_archivo_vacio_da_400(client, enqueued):
    response = await upload(client, b"")

    assert response.status_code == 400
    assert enqueued == []


async def test_pdf_falso_da_415(client):
    response = await upload(client, b"esto no es un pdf", filename="falso.pdf")

    assert response.status_code == 415


async def test_extension_no_permitida_da_415(client):
    response = await upload(client, b"MZ...", filename="virus.exe")

    assert response.status_code == 415


async def test_duplicado_da_409_con_el_id_del_existente(client, enqueued):
    first = await upload(client, b"mismo contenido")
    second = await upload(client, b"mismo contenido", filename="otro_nombre.txt")

    assert second.status_code == 409
    assert second.json()["document_id"] == first.json()["id"]
    assert len(enqueued) == 1  # el duplicado no se vuelve a encolar


async def test_resubir_un_failed_lo_reintenta(client, session_maker, enqueued, storage):
    content = b"Domicilio: Calle Falsa 123"
    failed = await add_document(
        session_maker, status=DocumentStatus.FAILED, content=content, error="FileNotFoundError"
    )

    response = await upload(client, content)

    assert response.status_code == 202
    body = response.json()
    assert body["id"] == str(failed.id)  # es el mismo documento, no uno nuevo
    assert body["status"] == "pending"
    assert body["error"] is None
    assert enqueued == [str(failed.id)]
    # El archivo vuelve a estar en disco (por si ese era el motivo del fallo).
    assert storage.read(f"{failed.content_hash}.txt") == content


async def test_resubir_uno_en_processing_sigue_dando_409(client, session_maker, enqueued):
    content = b"se esta procesando"
    await add_document(session_maker, status=DocumentStatus.PROCESSING, content=content)

    response = await upload(client, content)

    assert response.status_code == 409
    assert enqueued == []


# --- Lista --------------------------------------------------------------------


async def test_lista_vacia(client):
    response = await client.get("/documents")

    assert response.status_code == 200
    assert response.json() == []


async def test_lista_ordenada_por_fecha_con_progreso(client, session_maker):
    await add_document(session_maker, "viejo.pdf", minutes_ago=60, chunks=[("a", V), ("b", V)])
    await add_document(
        session_maker,
        "a_medias.pdf",
        status=DocumentStatus.PROCESSING,
        minutes_ago=30,
        chunks=[("a", V), ("b", None), ("c", None)],
    )
    await add_document(session_maker, "recien.pdf", status=DocumentStatus.PENDING)

    response = await client.get("/documents")

    rows = [(d["filename"], d["chunks_done"], d["chunks_total"]) for d in response.json()]
    assert rows == [
        ("recien.pdf", 0, 0),  # sin chunks: sale igual gracias al LEFT JOIN
        ("a_medias.pdf", 1, 3),  # COUNT(embedding) se salta los NULL
        ("viejo.pdf", 2, 2),
    ]


async def test_lista_respeta_el_limite(client, session_maker):
    for i in range(5):
        await add_document(session_maker, f"doc{i}.txt", minutes_ago=i)

    response = await client.get("/documents?limit=2")

    assert [d["filename"] for d in response.json()] == ["doc0.txt", "doc1.txt"]


@pytest.mark.parametrize("limit", [0, 101, 1_000_000])
async def test_limite_fuera_de_rango_da_422(client, limit):
    response = await client.get(f"/documents?limit={limit}")

    assert response.status_code == 422


# --- Detalle ------------------------------------------------------------------


async def test_get_documento_que_no_existe_da_404(client):
    response = await client.get("/documents/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404
