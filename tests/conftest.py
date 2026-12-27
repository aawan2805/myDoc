"""Piezas comunes para los tests de la API.

Los tests de la API usan una base de datos de verdad (Postgres + pgvector),
pero una aparte: `mydoc_test`. Se crea sola la primera vez y se vacía antes de
cada test, así que nunca toca tus documentos.

Lo que NO es nuestro se sustituye por falsos, para que los tests sean rápidos
y no dependan de nada externo:
- Celery: en vez de encolar, apuntamos qué documento se habría encolado.
- Ollama: un embedder y un chat falsos que responden al instante.
- Disco: los archivos se guardan en una carpeta temporal.

Cómo ejecutarlos (con `docker compose up db` levantado):
    uv run pytest
Si la BD no está accesible, los tests de la API se saltan (los de chunking no).
En el CI se define REQUIRE_TEST_DB=1: ahí, sin BD, fallan en vez de saltarse,
porque un test saltado cuenta como "verde" y no queremos mergear sin probar.
"""

import os

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://mydoc:mydoc@localhost:5432/mydoc_test"
)
# La app lee la configuración al importarse: le damos una URL válida antes.
os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)

from app.api import ask as ask_module  # noqa: E402
from app.api import documents as documents_module  # noqa: E402
from app.db import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import EMBEDDING_DIM, Base  # noqa: E402
from app.storage import LocalStorage  # noqa: E402


@pytest.fixture
def anyio_backend():
    # Los tests async los ejecuta anyio (viene con FastAPI) sobre asyncio.
    return "asyncio"


async def create_test_database() -> None:
    """Crea la BD `mydoc_test` si no existe (conectándonos a la BD `postgres`)."""
    base_url, db_name = TEST_DATABASE_URL.rsplit("/", 1)
    admin = create_async_engine(f"{base_url}/postgres", poolclass=NullPool, isolation_level="AUTOCOMMIT")
    try:
        async with admin.connect() as conn:
            exists = await conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": db_name})
            if not exists:
                await conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    finally:
        await admin.dispose()


@pytest.fixture
async def engine(anyio_backend):
    # NullPool: cada test abre y cierra sus conexiones. Así no se reutiliza una
    # conexión creada en el event loop de un test anterior (anyio crea uno por test).
    try:
        await create_test_database()
    except OSError as error:
        message = f"No hay Postgres para tests en {TEST_DATABASE_URL}: {error}"
        if os.environ.get("REQUIRE_TEST_DB") == "1":
            pytest.fail(message)
        pytest.skip(message)

    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
        # Cada test empieza con las tablas vacías.
        await conn.execute(text("TRUNCATE documents, chunks CASCADE"))
    yield engine
    await engine.dispose()


@pytest.fixture
def session_maker(engine):
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
def enqueued(monkeypatch):
    """Lista con los ids que la API habría mandado a Celery."""
    ids: list[str] = []

    class FakeTask:
        def delay(self, document_id: str) -> None:
            ids.append(document_id)

    monkeypatch.setattr(documents_module, "process_document", FakeTask())
    return ids


@pytest.fixture
def storage(monkeypatch, tmp_path):
    fake = LocalStorage(str(tmp_path))
    monkeypatch.setattr(documents_module, "storage", fake)
    return fake


class FakeEmbedder:
    """Todas las preguntas dan el mismo vector: [1, 0, 0, ...]."""

    def embed_query(self, question: str) -> list[float]:
        return unit_vector(0)


class FakeChat:
    """Apunta lo que recibe y responde siempre lo mismo."""

    calls: list[tuple[str, list]] = []

    async def answer(self, question: str, chunks) -> str:
        FakeChat.calls.append((question, chunks))
        return "Respuesta de prueba."


def unit_vector(position: int) -> list[float]:
    """Vector de 768 ceros con un 1 en `position`.

    Dos vectores con el 1 en el mismo sitio tienen distancia coseno 0
    (idénticos); en sitios distintos, distancia 1 (nada que ver).
    """
    vector = [0.0] * EMBEDDING_DIM
    vector[position] = 1.0
    return vector


@pytest.fixture
def fake_ollama(monkeypatch):
    FakeChat.calls = []
    monkeypatch.setattr(ask_module, "get_embedder", FakeEmbedder)
    monkeypatch.setattr(ask_module, "OllamaChat", FakeChat)
    return FakeChat


@pytest.fixture
async def client(session_maker, enqueued, storage, fake_ollama):
    async def test_session():
        async with session_maker() as session:
            yield session

    # Todas las peticiones usan la BD de tests en vez de la real.
    app.dependency_overrides[get_session] = test_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
