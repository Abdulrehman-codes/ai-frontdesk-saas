from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # JWT (Supabase uses HS256 with the JWT secret)
    supabase_jwt_secret: str = ""

    # LLM providers
    gemini_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""

    # Default model IDs
    default_llm_model: str = "gemini/gemini-2.5-flash"
    default_embedding_model: str = "models/text-embedding-004"

    # Google Calendar (optional)
    google_calendar_credentials_json: str = ""

    # App
    environment: str = "development"
    cors_origins: list[str] = ["http://localhost:3000"]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
