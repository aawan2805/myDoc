from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    gemini_api_key: str = ""
    anthropic_api_key: str = ""

    # Subida de documentos
    storage_dir: str = "storage"
    max_upload_mb: int = 20

    # Procesado en segundo plano
    redis_url: str = "redis://localhost:6379/0"
    embedding_model: str = "gemini-embedding-001"
    embedding_batch_size: int = 50
    # Un documento en pending/processing sin señal de vida durante este tiempo
    # se considera atascado y se vuelve a encolar.
    stuck_after_minutes: int = 10


settings = Settings()
