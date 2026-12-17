from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    anthropic_api_key: str = ""

    # Subida de documentos
    storage_dir: str = "storage"
    max_upload_mb: int = 20

    # Procesado en segundo plano
    redis_url: str = "redis://localhost:6379/0"
    # Ollama corre en tu ordenador. Desde Docker se llega a él por host.docker.internal.
    ollama_url: str = "http://localhost:11434"
    embedding_model: str = "embeddinggemma:300m"
    embedding_batch_size: int = 50
    # Un documento en pending/processing sin señal de vida durante este tiempo
    # se considera atascado y se vuelve a encolar.
    stuck_after_minutes: int = 10

    llm_model = "llama3.2:3b"
    llm_timeout = 120
    llm_num_predict = 150
    search_k = 4 # Para la búsqueda semántica
    max_distance = 0.6 # También es para la búsqueda semántica


settings = Settings()
