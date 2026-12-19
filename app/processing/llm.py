import httpx
from app.errors import LLMTimeout, LLMUnavailabe
from app.config import settings
from app.models import Chunk

class OllamaChat():
    async def answer(self, query: Annotated[list, Chunk], chunks: int):
        try:
            async with httpx.AsyncClient(base_url=settings.ollama_url, timeout=settings.llm_timeout, follow_redirects=True) as client:
                payload = {
                    "messages": [
                      {
                        "role": "system",
                        "content": settings.llm_system_query
                      },
                      {
                        "role": "user",
                        "content": query
                      }
                    ],
                    "stream": False,
                    "model": settings.llm_model,
                    "options": {
                        "num_predict": settings.llm_num_predict,   # Max tokens to generate (-1 for infinite)
                        "num_ctx": settings.llm_num_ctx      # Context window size
                    }
                }
                res = await client.post("/api/chat", json=payload)
                res.raise_for_status()
                return res.json()["message"]["content"]
        except httpx.TimeoutException:
            raise LLMTimeout
        except httpx.ConnectError:
            raise LLMUnavailabe

    


    


    
