import httpx
from app.errors import LLMTimeout, LLMUnavailabe
from app.config import settings
from app.models import Chunk

class OllamaChat():
    async def answer(self, question: str, chunks):
        l = [
            {"role": "system", "content": settings.llm_system_query}
        ]
        x = """"""
        for r in chunks:
            x += f"""
                <document nombre='{r.Chunk.document.filename}' pagina='{r.Chunk.page}'>
                    {r.Chunk.content}
                </document>
            """
        query = f"""            
            user:
            <documentos>
                {x}
            </documentos>
    
            <pregunta>
                {question}
            </pregunta>
        """
        l.append({
            {"role": "user", "content": query},
        })
        try:
            async with httpx.AsyncClient(base_url=settings.ollama_url, timeout=settings.llm_timeout, follow_redirects=True) as client:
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
        except httpx.ConnectError:
            raise LLMUnavailabe
        except httpx.HTTPStatusError:
            raise

    


    


    
