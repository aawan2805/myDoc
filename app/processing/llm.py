import httpx
from app.errors import LLMTimeout, LLMUnavailable
from app.config import settings

class OllamaChat():
    async def answer(self, question: str, chunks):
        l = [
            {"role": "system", "content": settings.llm_system_query}
        ]
        x = """"""
        for r in chunks:
            x += f"""
                <document nombre='{r.Document.filename}' pagina='{r.Chunk.page}'>
                    {r.Chunk.content}
                </document>
            """
        query = f"""            
            <documentos>
                {x}
            </documentos>
    
            <pregunta>
                {question}
            </pregunta>
        """
        l.append(
            {"role": "user", "content": query},
        )
        try:
            async with httpx.AsyncClient(base_url=settings.ollama_url, timeout=settings.llm_timeout) as client:
                payload = {
                    "messages": l,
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
        except (httpx.ConnectError, httpx.HTTPError):
            raise LLMUnavailable
        except:
            raise LLMUnavailable

    


    


    
