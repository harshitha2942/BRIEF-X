from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(tags=["Health"])


@router.get("/api/health")
def health_check() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "storage_backend": settings.active_storage_backend,
        "llm_provider": settings.llm_provider,
        "llm_configured": bool(
            settings.gemini_api_key if settings.llm_provider == "gemini" else settings.openai_api_key
        ),
    }
