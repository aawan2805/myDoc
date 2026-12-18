import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.errors import DocumentNotFound, DuplicateDocument
from app.models import Chunk
from app.schemas import AskOut
from app.processing.embeddings import get_embedder
from app.processing.llm import OllamaChat


router = APIRouter(prefix="/ask", tags=["ask"])

@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=AskOut)
async def ask(
    question: str,
    session: Annotated[AsyncSession, Depends(get_session)]
) -> Document:
    # Do the question's embedding
    embedded_question = await run_in_threadpool(get_embedder().embed_query, question)
    # Search in DB
    found_chunks_question = await (
        session.query(Chunk)
        .order_by(Chunk.embedding.cosine_distance(embedded_question))
        .limit(settings.search_k)
        .where(Chunk.max_distance=settings.max_distance)
        .all()
    )
    if not found_chunks_question:
        # No chunks found means we return the message "Couldnt find results satisfying this query"
        return AskOut(question=question, answer="", answer_at=now(), sources=[])
    # Send the embedded query to Ollama Client
    llm_response = await OllamaChat.answer(found_chunks_question)
    return llm_response
    
