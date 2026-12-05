from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_ENV_FILE), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BRIEFREADY"
    app_env: str = "development"
    debug: bool = False

    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    cors_origin_regex: str = ""

    jwt_secret: str = Field(
        default="briefready-dev-secret-change-in-production",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    storage_backend: Literal["auto", "supabase", "sqlite"] = "auto"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    database_url: str = ""
    sqlite_db_path: str = "./data/briefready.db"

    llm_provider: Literal["gemini", "openai"] = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_seconds: int = 45
    gemini_max_retries: int = 2

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    confidence_review_threshold: float = 0.70
    duplicate_similarity_threshold: float = 0.84
    max_upload_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_request_chars: int = 50_000

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def active_storage_backend(self) -> Literal["supabase", "sqlite"]:
        if self.storage_backend == "supabase":
            return "supabase"
        if self.storage_backend == "sqlite":
            return "sqlite"
        if self.supabase_url and self.supabase_service_role_key:
            return "supabase"
        return "sqlite"


@lru_cache
def get_settings() -> Settings:
    return Settings()
