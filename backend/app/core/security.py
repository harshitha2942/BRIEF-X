import hashlib
import hmac
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.errors import AuthenticationError
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.db.supabase_repo import SupabaseRepository

bearer_scheme = HTTPBearer(auto_error=False)

# Thread-safe short-lived cache for verified user tokens (keyed by SHA-256 hash, never raw tokens)
_AUTH_CACHE_TTL_SECONDS = 60.0
_AUTH_CACHE_MAX_ENTRIES = 512
_AUTH_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_AUTH_CACHE_LOCK = threading.Lock()


def _cache_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _get_cached_user(token: str) -> Optional[Dict[str, Any]]:
    key = _cache_key(token)
    now = time.monotonic()
    with _AUTH_CACHE_LOCK:
        entry = _AUTH_CACHE.get(key)
        if not entry:
            return None
        expires_at, user = entry
        if now >= expires_at:
            _AUTH_CACHE.pop(key, None)
            return None
        return user


def _set_cached_user(token: str, user: Dict[str, Any], token_exp: Optional[float] = None) -> None:
    key = _cache_key(token)
    ttl = _AUTH_CACHE_TTL_SECONDS
    if token_exp is not None:
        remaining = token_exp - time.time()
        if remaining <= 0:
            return
        ttl = min(ttl, remaining)
    expires_at = time.monotonic() + ttl
    with _AUTH_CACHE_LOCK:
        if len(_AUTH_CACHE) >= _AUTH_CACHE_MAX_ENTRIES:
            # Evict oldest inserted key
            oldest_key = next(iter(_AUTH_CACHE))
            _AUTH_CACHE.pop(oldest_key, None)
        _AUTH_CACHE[key] = (expires_at, user)


def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: Optional[str]) -> bool:
    if not stored_hash or not stored_hash.startswith("pbkdf2_sha256$"):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3:
        return False
    _, salt, expected_hex = parts
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def create_access_token(user_id: str, email: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_local_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if not payload.get("sub"):
            raise AuthenticationError("Invalid token subject.")
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Authentication token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid authentication token.") from exc


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    repo: DatabaseRepository = Depends(get_repository),
) -> Dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise AuthenticationError("Authentication required.")
    token = credentials.credentials

    if isinstance(repo, SupabaseRepository):
        cached = _get_cached_user(token)
        if cached is not None:
            return cached
        try:
            auth_client = repo.create_ephemeral_auth_client()
            user_resp = auth_client.auth.get_user(token)
            if user_resp and user_resp.user:
                supa_user = user_resp.user
                existing = repo.get_user_by_id(supa_user.id)
                if not existing:
                    existing = repo.create_user(
                        email=supa_user.email or "",
                        full_name=(supa_user.user_metadata or {}).get("full_name", ""),
                        user_id=supa_user.id,
                    )
                token_exp: Optional[float] = None
                try:
                    unverified = jwt.decode(token, options={"verify_signature": False})
                    if isinstance(unverified.get("exp"), (int, float)):
                        token_exp = float(unverified["exp"])
                except Exception:
                    pass
                _set_cached_user(token, existing, token_exp=token_exp)
                return existing
        except Exception:
            pass

    payload = decode_local_token(token)
    user = repo.get_user_by_id(str(payload["sub"]))
    if not user:
        raise AuthenticationError("User account not found.")
    return user
