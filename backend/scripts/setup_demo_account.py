"""
Backend-only CLI utility to configure the permanent BriefReady demo account in Supabase Auth + PostgreSQL.

Reads credentials strictly from backend environment variables / backend/.env:
- SUPABASE_URL
- SUPABASE_SERVICE_ROLE_KEY
- DEMO_USER_EMAIL (defaults to harshu@gmail.com)
- DEMO_USER_PASSWORD (required; never hardcoded or printed)

Usage:
    cd backend
    python scripts/setup_demo_account.py
"""

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.db.factory import get_repository
from app.services.demo_seed_service import ensure_demo_account


def main() -> int:
    get_settings.cache_clear()
    settings = get_settings()
    if not settings.demo_user_password:
        print("ERROR: DEMO_USER_PASSWORD is not set in backend environment / backend/.env.", file=sys.stderr)
        return 1

    repo = get_repository()
    result = ensure_demo_account(repo, settings=settings, sync_password=True)
    print(f"Demo account status: {result['status']}")
    print(f"Repository backend: {type(repo).__name__}")
    print(f"Demo user ({result['email']}): {result['user_action']} (id={result['user_id']})")
    for p in result["projects"]:
        print(f"  - [{p['state']}] {p['title']} (id={p['id']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
