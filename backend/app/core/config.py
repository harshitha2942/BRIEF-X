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
    frontend_base_url: str = "http://localhost:3000"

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
    supported_languages: str = "en,ta,te,hi"
    portal_rate_limit_per_minute: int = 60
    cron_secret: str = ""

    # Email Communication Settings (Resend API or SMTP)
    resend_api_key: str = ""
    resend_from_email: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True

    # WhatsApp Business Cloud API Settings
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_template_name: str = "briefready_project_update"
    whatsapp_template_language: str = "en"

    # Optional Demo Account (Backend-only seeding & non-secret indicator)
    demo_user_email: str = "harshu@gmail.com"
    demo_user_password: str = ""
    demo_seed_on_startup: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]
        if self.app_env.lower() == "production" and not self.debug:
            return [o for o in origins if "localhost" not in o and "127.0.0.1" not in o]
        return origins

    def resolve_frontend_base_url(self, request_origin: str | None = None) -> str:
        """Resolve public frontend URL without falling back to localhost in production."""
        configured = (self.frontend_base_url or "").strip().rstrip("/")
        is_prod = self.app_env.lower() == "production"
        is_local = "localhost" in configured or "127.0.0.1" in configured
        if configured and not (is_prod and is_local):
            return configured
        origin = (request_origin or "").strip().rstrip("/")
        if origin.startswith("http://") or origin.startswith("https://"):
            if not (is_prod and ("localhost" in origin or "127.0.0.1" in origin)):
                return origin
        if is_prod:
            return ""
        return "http://localhost:3000"

    @property
    def supported_language_list(self) -> List[str]:
        return [lang.strip().lower() for lang in self.supported_languages.split(",") if lang.strip()]

    @property
    def email_configured(self) -> bool:
        return bool(self.resend_api_key.strip() or (self.smtp_host.strip() and self.smtp_from_email.strip()))

    @property
    def whatsapp_configured(self) -> bool:
        return bool(self.whatsapp_access_token.strip() and self.whatsapp_phone_number_id.strip())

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
