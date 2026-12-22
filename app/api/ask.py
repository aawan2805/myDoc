from typing import Annotated
from pydantic import BaseModel
from fastapi import APIRouter, Depends, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.models import Chunk, Document, DocumentStatus
from app.schemas import AskOut, ChunkOut, SourceOut
from app.processing.embeddings import get_embedder
from app.processing.llm import OllamaChat
from app.errors import LLMUnavailable
from datetime import datetime, timezone
import httpx


router = APIRouter(prefix="/ask", tags=["ask"])

class AskIn(BaseModel):
    question: str

@router.post("", status_code=status.HTTP_200_OK, response_model=AskOut)
async def ask(
    body: AskIn,
    session: Annotated[AsyncSession, Depends(get_session)]
) -> AskOut:
    # Do the question's embedding
    try:
        embedded_question = await run_in_threadpool(get_embedder().embed_query, body.question)
    except httpx.HTTPError:
        raise LLMUnavailable
    # Search in DB
    distancia_expr = Chunk.embedding.cosine_distance(embedded_question)
    result = await session.execute(
        select(Chunk, Document, distancia_expr.label("distancia"))
        .join(Chunk.document)
        .where(Document.status == DocumentStatus.READY)
        .where(distancia_expr < settings.max_distance)
        .order_by(distancia_expr)
        .limit(settings.search_k)
    )
    found_chunks_question = result.all()

    if not found_chunks_question:
        # No chunks found means we return the message "Couldnt find results satisfying this query"
        return AskOut(question=body.question, answer=settings.llm_no_data_found_message, answer_at=datetime.now(timezone.utc), sources=[])

    source_out = {}
    for chunk in found_chunks_question:
        if chunk.Document.id not in source_out:
            source_out[chunk.Document.id] = SourceOut(document=chunk.Document, chunks=[])

    for chunk in found_chunks_question:
        aux = ChunkOut(id=chunk.Chunk.id, chunk_index=chunk.Chunk.chunk_index, content=chunk.Chunk.content, page=chunk.Chunk.page or None, distance=chunk.distancia)
        source_out[chunk.Document.id].chunks.append(aux)

    # Send the embedded query to Ollama Client
    llm_response = await OllamaChat().answer(body.question, found_chunks_question)
    return AskOut(question=body.question, answer=llm_response, answer_at=datetime.now(timezone.utc), sources=list(source_out.values()))

