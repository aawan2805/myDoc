import httpx
from app.api.errors import LLMTimeout, LLMUnavailabe
from app.config import settings
from typing import Annotated
from app.models import Chunk

class OllamaChat():
  async def answer(self, query: Annotated[list, Chunk], chunks: int):
    system_prompt = ""
    docs = ""
    question = ""

    llm_query = system_prompt + docs + question

    try:
        async with httpx.AsyncClient(base_url=settings.ollama_url, timeout=settings.llm_timeout, follow_redirects=True) as client:
            payload = {
                "messages": [
                  {
                    "role": "system",
                    "content": "Eres un asistente útil."
                  },
                  {
                    "role": "user",
                    "content": "Hola, ¿cómo estás?"
                  }
                ],
                "stream", False,
                "model": settings.llm_model,
                "options": {
                    "num_predict": settings.num_predict,   # Max tokens to generate (-1 for infinite)
                    "num_ctx": settings.num_ctx,      # Context window size
                }
            }
            res = await client.post("/api/chat", json=payload)
            res.raise_for_status()
            return res.json()["messages"]["content"]
    except httpx.TimeoutException:
        raise LLMTimeout
    except httpx.ConnectError:
        raise LLMUnavailabe

    


    


    
