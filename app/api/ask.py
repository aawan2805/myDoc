from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session
from app.models import Chunk, Document, DocumentStatus
from app.schemas import AskOut
from app.processing.embeddings import get_embedder
from app.processing.llm import OllamaChat
from datetime import datetime, timezone

router = APIRouter(prefix="/ask", tags=["ask"])

@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=AskOut)
async def ask(
    question: str,
    session: Annotated[AsyncSession, Depends(get_session)]
) -> Document:
    # Do the question's embedding
    embedded_question = await run_in_threadpool(get_embedder().embed_query, question)
    # Search in DB
    distancia_expr = Chunk.embedding.cosine_distance(embedded_question)
    result = await session.execute(
        select(Chunk, distancia_expr.label("distancia"))
        .options(joinedload(Chunk.document))
        .where(Document=DocumentStatus.READY)
        .where(distancia_expr < settings.max_distance)
        .order_by(distancia_expr)
        .limit(settings.search_k)
    )
    found_chunks_question = result.all()


    if not found_chunks_question:
        # No chunks found means we return the message "Couldnt find results satisfying this query"
        return AskOut(question=question, answer="Lacking info.", answer_at=datetime.now(timezone.utc), sources=[])
    # Send the embedded query to Ollama Client
    x = """"""
    for r in found_chunks_question:
        x += f"""
            <document nombre='{r.chunk.document.filename}' pagina='{r.chunk.page}'>
                {r.content}
            </document>
        """
    query = f"""
        system: {settings.llm_system_query}
        
        user:
        <documentos>
            {x}
        </documentos>

        <pregunta>
            {question}
        </pregunta>
    """
    llm_response = await OllamaChat.answer(query)    
    return llm_response
    
