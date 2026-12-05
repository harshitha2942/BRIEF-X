from functools import lru_cache

from app.core.config import get_settings
from app.db.base import DatabaseRepository
from app.db.sqlite_repo import SQLiteRepository
from app.db.supabase_repo import SupabaseRepository


@lru_cache
def get_repository() -> DatabaseRepository:
    settings = get_settings()
    if settings.active_storage_backend == "supabase":
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise RuntimeError(
                "STORAGE_BACKEND=supabase requires SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY."
            )
        return SupabaseRepository(
            supabase_url=settings.supabase_url,
            service_role_key=settings.supabase_service_role_key,
            anon_key=settings.supabase_anon_key,
        )
    return SQLiteRepository(db_path=settings.sqlite_db_path)
