from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    gemini_api_key: str = ""
    anthropic_api_key: str = ""

    # Subida de documentos
    storage_dir: str = "storage"
    max_upload_mb: int = 20


settings = Settings()
