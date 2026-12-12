from fastapi import APIRouter, Depends, status

from app.core.config import get_settings
from app.core.errors import AuthenticationError, BriefReadyError
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.db.supabase_repo import SupabaseRepository
from app.models.schemas import AuthResponse, LoginRequest, SignupRequest, UserOut

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _user_out(user_record: dict) -> UserOut:
    settings = get_settings()
    demo_email = (settings.demo_user_email or "").strip().lower()
    email = (user_record.get("email") or "").strip().lower()
    is_demo = bool(demo_email and email == demo_email)
    return UserOut(**user_record, is_demo=is_demo)


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, repo: DatabaseRepository = Depends(get_repository)) -> AuthResponse:
    if isinstance(repo, SupabaseRepository):
        existing_profile = repo.get_user_by_email(payload.email)
        if existing_profile:
            raise BriefReadyError(
                "An account with this email already exists.",
                status_code=409,
                code="EMAIL_EXISTS",
            )
        created_uid: str | None = None
        try:
            admin_res = repo.client.auth.admin.create_user(
                {
                    "email": payload.email,
                    "password": payload.password,
                    "email_confirm": True,
                    "user_metadata": {"full_name": payload.full_name},
                }
            )
            if not admin_res.user:
                raise BriefReadyError("Could not register user with Supabase Auth.", status_code=400)
            created_uid = admin_res.user.id
            user_record = repo.create_user(
                email=payload.email,
                full_name=payload.full_name,
                user_id=created_uid,
            )
            auth_client = repo.create_ephemeral_auth_client()
            session_res = auth_client.auth.sign_in_with_password(
                {"email": payload.email, "password": payload.password}
            )
            token = (
                session_res.session.access_token
                if session_res.session
                else create_access_token(user_record["id"], user_record["email"])
            )
            repo.create_audit_log(
                user_id=user_record["id"],
                event_type="USER_SIGNUP",
                summary=f"User {user_record['email']} signed up.",
            )
            return AuthResponse(access_token=token, user=_user_out(user_record))
        except BriefReadyError:
            raise
        except Exception as exc:
            if created_uid:
                try:
                    repo.client.auth.admin.delete_user(created_uid)
                except Exception:
                    pass
            msg = str(exc)
            if "already been registered" in msg.lower() or "already exists" in msg.lower():
                raise BriefReadyError(
                    "An account with this email already exists.",
                    status_code=409,
                    code="EMAIL_EXISTS",
                ) from exc
            raise BriefReadyError(f"Signup failed: {exc}", status_code=400) from exc

    existing = repo.get_user_by_email(payload.email)
    if existing:
        raise BriefReadyError(
            "An account with this email already exists.",
            status_code=409,
            code="EMAIL_EXISTS",
        )
    pw_hash = hash_password(payload.password)
    user_record = repo.create_user(
        email=payload.email,
        full_name=payload.full_name,
        password_hash=pw_hash,
    )
    token = create_access_token(user_record["id"], user_record["email"])
    repo.create_audit_log(
        user_id=user_record["id"],
        event_type="USER_SIGNUP",
        summary=f"User {user_record['email']} signed up.",
    )
    return AuthResponse(access_token=token, user=_user_out(user_record))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, repo: DatabaseRepository = Depends(get_repository)) -> AuthResponse:
    if isinstance(repo, SupabaseRepository):
        try:
            auth_client = repo.create_ephemeral_auth_client()
            auth_res = auth_client.auth.sign_in_with_password(
                {"email": payload.email, "password": payload.password}
            )
            if not auth_res.user or not auth_res.session:
                raise AuthenticationError("Invalid email or password.")
            user_record = repo.get_user_by_id(auth_res.user.id)
            if not user_record:
                user_record = repo.create_user(
                    email=auth_res.user.email or payload.email,
                    full_name=(auth_res.user.user_metadata or {}).get("full_name", ""),
                    user_id=auth_res.user.id,
                )
            repo.create_audit_log(
                user_id=user_record["id"],
                event_type="USER_LOGIN",
                summary=f"User {user_record['email']} logged in.",
            )
            return AuthResponse(
                access_token=auth_res.session.access_token,
                user=_user_out(user_record),
            )
        except AuthenticationError:
            raise
        except Exception as exc:
            raise AuthenticationError("Invalid email or password.") from exc

    user_record = repo.get_user_by_email(payload.email)
    if not user_record or not verify_password(payload.password, user_record.get("password_hash")):
        raise AuthenticationError("Invalid email or password.")
    token = create_access_token(user_record["id"], user_record["email"])
    repo.create_audit_log(
        user_id=user_record["id"],
        event_type="USER_LOGIN",
        summary=f"User {user_record['email']} logged in.",
    )
    return AuthResponse(access_token=token, user=_user_out(user_record))


@router.get("/me", response_model=UserOut)
def me(current_user: dict = Depends(get_current_user)) -> UserOut:
    return _user_out(current_user)
