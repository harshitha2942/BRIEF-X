import copy
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from supabase import Client, ClientOptions, create_client

from app.core.concurrency import run_parallel
from app.db.base import DatabaseRepository

_USER_COLS = "id, email, full_name, created_at, updated_at"
_PROJECT_COLS = (
    "id, user_id, title, raw_request, normalized_request, status, "
    "completeness_score, completeness_breakdown, last_error, created_at, updated_at"
)
_PROJECT_COLS_R3 = (
    _PROJECT_COLS
    + ", detected_language, language_confidence, preferred_client_language, language_metadata"
)
_DOC_COLS = "id, project_id, user_id, filename, file_type, file_size_bytes, extracted_text, created_at"
_REQ_COLS = (
    "id, project_id, user_id, code, title, description, category, status, "
    "human_review_status, confidence_score, source_evidence, source_span, "
    "classification_reason, suggested_clarification, is_inferred, needs_human_review, "
    "validation_flags, depends_on, conflict_with, created_at, updated_at"
)
_REQ_COLS_R3 = (
    _REQ_COLS
    + ", original_text, original_language, language_confidence, english_interpretation"
)
_QUESTION_COLS = (
    "id, project_id, user_id, requirement_id, related_requirement_code, "
    "question_text, priority, impact_dimensions, explanation, suggested_options, "
    "user_answer, status, created_at, updated_at"
)
_QUESTION_COLS_R3 = _QUESTION_COLS + ", preferred_language, question_text_en"
_AUDIT_COLS = "id, project_id, user_id, event_type, summary, metadata, created_at"

_INTERNAL_SNAPSHOT_EVENTS = {
    "PROJECT_SCOPE_SNAPSHOT",
    "PROJECT_PROPOSAL_SNAPSHOT",
    "ROUND3_SHARE_LINK_SNAPSHOT",
    "ROUND3_CLIENT_RESPONSE_SNAPSHOT",
    "ROUND3_CLIENT_APPROVAL_SNAPSHOT",
    "ROUND3_REQ_VERSION_SNAPSHOT",
    "ROUND3_REVIEWER_COMMENT_SNAPSHOT",
    "ROUND3_IMPACT_RECORD_SNAPSHOT",
    "ROUND3_NOTIF_PREF_SNAPSHOT",
    "ROUND3_COMM_LOG_SNAPSHOT",
    "ROUND3_PROJ_META_SNAPSHOT",
    "ROUND3_REQ_META_SNAPSHOT",
    "ROUND3_Q_META_SNAPSHOT",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SupabaseRepository(DatabaseRepository):
    """Supabase PostgreSQL repository using server-side service client with explicit user_id ownership guards."""

    def __init__(self, supabase_url: str, service_role_key: str, anon_key: str = "") -> None:
        self.supabase_url = supabase_url
        self.service_role_key = service_role_key
        self.anon_key = anon_key
        self._tls = threading.local()
        self._schema_lock = threading.Lock()
        self._missing_schema: Dict[str, float] = {}
        self._cache_lock = threading.Lock()
        self._read_cache: Dict[Tuple[Any, ...], Tuple[float, Any]] = {}
        self._read_ttl_seconds = 45.0
        self._schema_ttl_seconds = 600.0

    def _is_schema_missing(self, key: str) -> bool:
        now = time.monotonic()
        with self._schema_lock:
            exp = self._missing_schema.get(key)
            if exp is None:
                return False
            if now >= exp:
                self._missing_schema.pop(key, None)
                return False
            return True

    def _mark_schema_missing(self, key: str) -> None:
        with self._schema_lock:
            self._missing_schema[key] = time.monotonic() + self._schema_ttl_seconds

    def _cached(self, key: Tuple[Any, ...], loader: Callable[[], Any]) -> Any:
        now = time.monotonic()
        with self._cache_lock:
            entry = self._read_cache.get(key)
            if entry and now < entry[0]:
                return copy.deepcopy(entry[1])
        value = loader()
        with self._cache_lock:
            if len(self._read_cache) >= 1024:
                oldest = next(iter(self._read_cache))
                self._read_cache.pop(oldest, None)
            self._read_cache[key] = (time.monotonic() + self._read_ttl_seconds, copy.deepcopy(value))
        return value

    def _invalidate(self, user_id: Optional[str] = None, project_id: Optional[str] = None) -> None:
        with self._cache_lock:
            if user_id is None and project_id is None:
                self._read_cache.clear()
                return
            for k in list(self._read_cache.keys()):
                if k[0] == "*":
                    self._read_cache.pop(k, None)
                    continue
                if user_id and k[0] != user_id:
                    continue
                if project_id is None or k[1] in (project_id, "*"):
                    self._read_cache.pop(k, None)

    @property
    def client(self) -> Client:
        """Return a thread-local Supabase Client so concurrent worker threads never race on httpx sockets."""
        cli = getattr(self._tls, "client", None)
        if cli is None:
            opts = ClientOptions(auto_refresh_token=False, persist_session=False)
            cli = create_client(self.supabase_url, self.service_role_key, options=opts)
            self._tls.client = cli
        return cli

    def create_ephemeral_auth_client(self) -> Client:
        """Return a fresh stateless Supabase client for user auth calls so self.client never switches JWTs."""
        opts = ClientOptions(auto_refresh_token=False, persist_session=False)
        key = self.anon_key or self.service_role_key
        return create_client(self.supabase_url, key, options=opts)

    # --- Users ---
    def create_user(
        self,
        email: str,
        full_name: str,
        password_hash: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        uid = user_id or str(uuid.uuid4())
        payload = {
            "id": uid,
            "email": email.lower().strip(),
            "full_name": full_name.strip(),
        }
        res = self.client.table("users").upsert(payload).execute()
        return res.data[0]

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("users")
            .select(_USER_COLS)
            .eq("email", email.lower().strip())
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        res = self.client.table("users").select(_USER_COLS).eq("id", user_id).limit(1).execute()
        return res.data[0] if res.data else None

    # --- Projects ---
    def create_project(self, user_id: str, title: str, raw_request: str) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "title": title,
            "raw_request": raw_request,
            "status": "DRAFT",
            "completeness_score": 0.0,
            "completeness_breakdown": {},
        }
        res = self.client.table("projects").insert(payload).execute()
        self._invalidate(user_id=user_id)
        return res.data[0]

    def list_projects_for_user(
        self, user_id: str, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            res = (
                self.client.table("projects")
                .select(_PROJECT_COLS)
                .eq("user_id", user_id)
                .order("updated_at", desc=True)
                .range(offset, offset + limit - 1)
                .execute()
            )
            return res.data or []

        return self._cached((user_id, "*", "projects_list", limit, offset), _load)

    def list_project_summary_aggregates(
        self, user_id: str, project_ids: List[str]
    ) -> Dict[str, Dict[str, Any]]:
        if not project_ids:
            return {}
        key_ids = tuple(sorted(project_ids))

        def _load() -> Dict[str, Dict[str, Any]]:
            agg: Dict[str, Dict[str, Any]] = {
                pid: {
                    "requirement_counts": {"CONFIRMED": 0, "MISSING": 0, "AMBIGUOUS": 0, "CONFLICTING": 0},
                    "open_questions_count": 0,
                    "latest_brief_version": None,
                }
                for pid in project_ids
            }

            def _fetch_reqs() -> List[Dict[str, Any]]:
                return (
                    self.client.table("requirements")
                    .select("project_id, status")
                    .eq("user_id", user_id)
                    .in_("project_id", project_ids)
                    .execute()
                    .data
                    or []
                )

            def _fetch_qs() -> List[Dict[str, Any]]:
                return (
                    self.client.table("questions")
                    .select("project_id, status")
                    .eq("user_id", user_id)
                    .eq("status", "OPEN")
                    .in_("project_id", project_ids)
                    .execute()
                    .data
                    or []
                )

            def _fetch_briefs() -> List[Dict[str, Any]]:
                return (
                    self.client.table("brief_versions")
                    .select("project_id, version_number")
                    .eq("user_id", user_id)
                    .in_("project_id", project_ids)
                    .execute()
                    .data
                    or []
                )

            reqs_rows, qs_rows, brief_rows = run_parallel(_fetch_reqs, _fetch_qs, _fetch_briefs)

            for row in reqs_rows:
                pid = row.get("project_id")
                st = row.get("status")
                if pid in agg and st in agg[pid]["requirement_counts"]:
                    agg[pid]["requirement_counts"][st] += 1

            for row in qs_rows:
                pid = row.get("project_id")
                if pid in agg:
                    agg[pid]["open_questions_count"] += 1

            for row in brief_rows:
                pid = row.get("project_id")
                ver = row.get("version_number")
                if pid in agg and ver is not None:
                    cur = agg[pid]["latest_brief_version"]
                    if cur is None or int(ver) > int(cur):
                        agg[pid]["latest_brief_version"] = int(ver)

            return agg

        proj_scope = project_ids[0] if len(project_ids) == 1 else "*"
        return self._cached((user_id, proj_scope, "aggregates", key_ids), _load)

    def get_project_for_user(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        def _load() -> Optional[Dict[str, Any]]:
            fell_back = False
            if self._is_schema_missing("r3:projects"):
                fell_back = True
                res = (
                    self.client.table("projects")
                    .select(_PROJECT_COLS)
                    .eq("id", project_id)
                    .eq("user_id", user_id)
                    .limit(1)
                    .execute()
                )
            else:
                try:
                    res = (
                        self.client.table("projects")
                        .select(_PROJECT_COLS_R3)
                        .eq("id", project_id)
                        .eq("user_id", user_id)
                        .limit(1)
                        .execute()
                    )
                except Exception as exc:
                    if not self._is_missing_schema_error(exc):
                        raise
                    self._mark_schema_missing("r3:projects")
                    fell_back = True
                    res = (
                        self.client.table("projects")
                        .select(_PROJECT_COLS)
                        .eq("id", project_id)
                        .eq("user_id", user_id)
                        .limit(1)
                        .execute()
                    )
            if not res.data:
                return None
            row = res.data[0]
            if fell_back:
                metas = self._list_snapshot_items("ROUND3_PROJ_META_SNAPSHOT", project_id=project_id, user_id=user_id)
                if metas:
                    for k, v in metas[0].items():
                        row[k] = v
            row.setdefault("detected_language", "en")
            row.setdefault("language_confidence", 1.0)
            row.setdefault("preferred_client_language", "en")
            row.setdefault("language_metadata", {})
            return row

        return self._cached((user_id, project_id, "project"), _load)

    def update_project(
        self, project_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        updates = dict(fields)
        updates["updated_at"] = _utc_now()
        r3_keys = ("detected_language", "language_confidence", "preferred_client_language", "language_metadata")
        self._invalidate(user_id=user_id, project_id=project_id)
        if self._is_schema_missing("r3:projects"):
            trimmed = {k: v for k, v in updates.items() if k not in r3_keys}
            res = (
                self.client.table("projects")
                .update(trimmed)
                .eq("id", project_id)
                .eq("user_id", user_id)
                .execute()
            )
            r3_meta = {k: updates[k] for k in r3_keys if k in updates}
            if r3_meta and res.data:
                self.create_audit_log(
                    user_id=user_id,
                    project_id=project_id,
                    event_type="ROUND3_PROJ_META_SNAPSHOT",
                    summary=project_id,
                    metadata=r3_meta,
                )
                return {**res.data[0], **r3_meta}
            return res.data[0] if res.data else None
        try:
            res = (
                self.client.table("projects")
                .update(updates)
                .eq("id", project_id)
                .eq("user_id", user_id)
                .execute()
            )
            return res.data[0] if res.data else None
        except Exception as exc:
            if not self._is_missing_schema_error(exc):
                raise
            self._mark_schema_missing("r3:projects")
            trimmed = {k: v for k, v in updates.items() if k not in r3_keys}
            res = (
                self.client.table("projects")
                .update(trimmed)
                .eq("id", project_id)
                .eq("user_id", user_id)
                .execute()
            )
            r3_meta = {k: updates[k] for k in r3_keys if k in updates}
            if r3_meta and res.data:
                self.create_audit_log(
                    user_id=user_id,
                    project_id=project_id,
                    event_type="ROUND3_PROJ_META_SNAPSHOT",
                    summary=project_id,
                    metadata=r3_meta,
                )
                return {**res.data[0], **r3_meta}
            return res.data[0] if res.data else None

    def delete_project(self, project_id: str, user_id: str) -> bool:
        self._invalidate(user_id=user_id, project_id=project_id)
        res = (
            self.client.table("projects")
            .delete()
            .eq("id", project_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(res.data)

    # --- Documents ---
    def create_document(
        self,
        project_id: str,
        user_id: str,
        filename: str,
        file_type: str,
        file_size_bytes: int,
        extracted_text: str,
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "filename": filename,
            "file_type": file_type,
            "file_size_bytes": file_size_bytes,
            "extracted_text": extracted_text,
        }
        res = self.client.table("documents").insert(payload).execute()
        self._invalidate(user_id=user_id, project_id=project_id)
        return res.data[0]

    def list_documents_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            res = (
                self.client.table("documents")
                .select(_DOC_COLS)
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .execute()
            )
            return res.data or []

        return self._cached((user_id, project_id, "documents"), _load)

    # --- Requirements ---
    def replace_requirements_for_project(
        self,
        project_id: str,
        user_id: str,
        requirements: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        self._invalidate(user_id=user_id, project_id=project_id)
        self.client.table("requirements").delete().eq("project_id", project_id).eq(
            "user_id", user_id
        ).execute()
        if not requirements:
            return []
        rows = []
        for req in requirements:
            rows.append(
                {
                    "id": req.get("id") or str(uuid.uuid4()),
                    "project_id": project_id,
                    "user_id": user_id,
                    "code": req["code"],
                    "title": req["title"],
                    "description": req["description"],
                    "category": req["category"],
                    "status": req["status"],
                    "human_review_status": req.get("human_review_status", "PENDING"),
                    "confidence_score": float(req["confidence_score"]),
                    "source_evidence": req.get("source_evidence"),
                    "source_span": req.get("source_span"),
                    "classification_reason": req["classification_reason"],
                    "suggested_clarification": req.get("suggested_clarification"),
                    "is_inferred": bool(req.get("is_inferred", False)),
                    "needs_human_review": bool(req.get("needs_human_review", False)),
                    "validation_flags": req.get("validation_flags", []),
                    "depends_on": req.get("depends_on", []),
                    "conflict_with": req.get("conflict_with", []),
                    "original_text": req.get("original_text"),
                    "original_language": req.get("original_language", "en"),
                    "language_confidence": float(req.get("language_confidence", 1.0)),
                    "english_interpretation": req.get("english_interpretation"),
                    **({"embedding": req["embedding"]} if req.get("embedding") is not None else {}),
                }
            )
        r3_req_keys = {"original_text", "original_language", "language_confidence", "english_interpretation"}

        def _insert_trimmed() -> List[Dict[str, Any]]:
            trimmed_rows = [{k: v for k, v in r.items() if k not in r3_req_keys} for r in rows]
            res = self.client.table("requirements").insert(trimmed_rows).execute()
            meta_by_id = {
                r["id"]: {k: r.get(k) for k in r3_req_keys}
                for r in rows
            }
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_REQ_META_SNAPSHOT",
                summary=project_id,
                metadata={"by_id": meta_by_id},
            )
            data = res.data or []
            for row in data:
                if row.get("id") in meta_by_id:
                    row.update(meta_by_id[row["id"]])
            return data

        if self._is_schema_missing("r3:requirements"):
            return _insert_trimmed()
        try:
            res = self.client.table("requirements").insert(rows).execute()
            return res.data or []
        except Exception as exc:
            if not self._is_missing_schema_error(exc):
                raise
            self._mark_schema_missing("r3:requirements")
            return _insert_trimmed()

    def list_requirements_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            fell_back = False
            if self._is_schema_missing("r3:requirements"):
                fell_back = True
                res = (
                    self.client.table("requirements")
                    .select(_REQ_COLS)
                    .eq("project_id", project_id)
                    .eq("user_id", user_id)
                    .order("code")
                    .execute()
                )
            else:
                try:
                    res = (
                        self.client.table("requirements")
                        .select(_REQ_COLS_R3)
                        .eq("project_id", project_id)
                        .eq("user_id", user_id)
                        .order("code")
                        .execute()
                    )
                except Exception as exc:
                    if not self._is_missing_schema_error(exc):
                        raise
                    self._mark_schema_missing("r3:requirements")
                    fell_back = True
                    res = (
                        self.client.table("requirements")
                        .select(_REQ_COLS)
                        .eq("project_id", project_id)
                        .eq("user_id", user_id)
                        .order("code")
                        .execute()
                    )
            rows = res.data or []
            if fell_back:
                metas = self._list_snapshot_items("ROUND3_REQ_META_SNAPSHOT", project_id=project_id, user_id=user_id)
                by_id = metas[0].get("by_id", {}) if metas else {}
                for r in rows:
                    if r.get("id") in by_id:
                        r.update(by_id[r["id"]])
            for r in rows:
                r.setdefault("original_language", "en")
                r.setdefault("language_confidence", 1.0)
            return rows

        return self._cached((user_id, project_id, "requirements"), _load)

    def get_requirement_for_user(self, requirement_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        if self._is_schema_missing("r3:requirements"):
            res = (
                self.client.table("requirements")
                .select(_REQ_COLS)
                .eq("id", requirement_id)
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
        else:
            try:
                res = (
                    self.client.table("requirements")
                    .select(_REQ_COLS_R3)
                    .eq("id", requirement_id)
                    .eq("user_id", user_id)
                    .limit(1)
                    .execute()
                )
            except Exception as exc:
                if not self._is_missing_schema_error(exc):
                    raise
                self._mark_schema_missing("r3:requirements")
                res = (
                    self.client.table("requirements")
                    .select(_REQ_COLS)
                    .eq("id", requirement_id)
                    .eq("user_id", user_id)
                    .limit(1)
                    .execute()
                )
        if not res.data:
            return None
        row = res.data[0]
        row.setdefault("original_language", "en")
        row.setdefault("language_confidence", 1.0)
        return row

    def update_requirement(
        self, requirement_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        updates = dict(fields)
        updates["updated_at"] = _utc_now()
        r3_req_keys = {"original_text", "original_language", "language_confidence", "english_interpretation"}
        if self._is_schema_missing("r3:requirements"):
            trimmed = {k: v for k, v in updates.items() if k not in r3_req_keys}
            res = (
                self.client.table("requirements")
                .update(trimmed)
                .eq("id", requirement_id)
                .eq("user_id", user_id)
                .execute()
            )
        else:
            try:
                res = (
                    self.client.table("requirements")
                    .update(updates)
                    .eq("id", requirement_id)
                    .eq("user_id", user_id)
                    .execute()
                )
            except Exception as exc:
                if not self._is_missing_schema_error(exc):
                    raise
                self._mark_schema_missing("r3:requirements")
                trimmed = {k: v for k, v in updates.items() if k not in r3_req_keys}
                res = (
                    self.client.table("requirements")
                    .update(trimmed)
                    .eq("id", requirement_id)
                    .eq("user_id", user_id)
                    .execute()
                )
        row = res.data[0] if res.data else None
        self._invalidate(user_id=user_id, project_id=row.get("project_id") if row else None)
        return row

    # --- Questions ---
    def replace_questions_for_project(
        self,
        project_id: str,
        user_id: str,
        questions: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        self._invalidate(user_id=user_id, project_id=project_id)
        self.client.table("questions").delete().eq("project_id", project_id).eq(
            "user_id", user_id
        ).execute()
        if not questions:
            return []
        rows = []
        for q in questions:
            rows.append(
                {
                    "id": q.get("id") or str(uuid.uuid4()),
                    "project_id": project_id,
                    "user_id": user_id,
                    "requirement_id": q.get("requirement_id"),
                    "related_requirement_code": q.get("related_requirement_code"),
                    "question_text": q["question_text"],
                    "priority": q["priority"],
                    "impact_dimensions": q.get("impact_dimensions", []),
                    "explanation": q["explanation"],
                    "suggested_options": q.get("suggested_options", []),
                    "user_answer": q.get("user_answer"),
                    "status": q.get("status", "OPEN"),
                    "preferred_language": q.get("preferred_language", "en"),
                    "question_text_en": q.get("question_text_en"),
                }
            )

        def _insert_trimmed() -> List[Dict[str, Any]]:
            trimmed = [{k: v for k, v in q.items() if k not in {"preferred_language", "question_text_en"}} for q in rows]
            res = self.client.table("questions").insert(trimmed).execute()
            meta_by_id = {
                q["id"]: {"preferred_language": q.get("preferred_language", "en"), "question_text_en": q.get("question_text_en")}
                for q in rows
            }
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_Q_META_SNAPSHOT",
                summary=project_id,
                metadata={"by_id": meta_by_id},
            )
            data = res.data or []
            for row in data:
                if row.get("id") in meta_by_id:
                    row.update(meta_by_id[row["id"]])
            return data

        if self._is_schema_missing("r3:questions"):
            return _insert_trimmed()
        try:
            res = self.client.table("questions").insert(rows).execute()
            return res.data or []
        except Exception as exc:
            if not self._is_missing_schema_error(exc):
                raise
            self._mark_schema_missing("r3:questions")
            return _insert_trimmed()

    def list_questions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            fell_back = False
            if self._is_schema_missing("r3:questions"):
                fell_back = True
                res = (
                    self.client.table("questions")
                    .select(_QUESTION_COLS)
                    .eq("project_id", project_id)
                    .eq("user_id", user_id)
                    .order("created_at")
                    .execute()
                )
            else:
                try:
                    res = (
                        self.client.table("questions")
                        .select(_QUESTION_COLS_R3)
                        .eq("project_id", project_id)
                        .eq("user_id", user_id)
                        .order("created_at")
                        .execute()
                    )
                except Exception as exc:
                    if not self._is_missing_schema_error(exc):
                        raise
                    self._mark_schema_missing("r3:questions")
                    fell_back = True
                    res = (
                        self.client.table("questions")
                        .select(_QUESTION_COLS)
                        .eq("project_id", project_id)
                        .eq("user_id", user_id)
                        .order("created_at")
                        .execute()
                    )
            rows = res.data or []
            if fell_back:
                metas = self._list_snapshot_items("ROUND3_Q_META_SNAPSHOT", project_id=project_id, user_id=user_id)
                by_id = metas[0].get("by_id", {}) if metas else {}
                for q in rows:
                    if q.get("id") in by_id:
                        q.update(by_id[q["id"]])
            for q in rows:
                q.setdefault("preferred_language", "en")
            return rows

        return self._cached((user_id, project_id, "questions"), _load)

    def get_question_for_user(self, question_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        if self._is_schema_missing("r3:questions"):
            res = (
                self.client.table("questions")
                .select(_QUESTION_COLS)
                .eq("id", question_id)
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
        else:
            try:
                res = (
                    self.client.table("questions")
                    .select(_QUESTION_COLS_R3)
                    .eq("id", question_id)
                    .eq("user_id", user_id)
                    .limit(1)
                    .execute()
                )
            except Exception as exc:
                if not self._is_missing_schema_error(exc):
                    raise
                self._mark_schema_missing("r3:questions")
                res = (
                    self.client.table("questions")
                    .select(_QUESTION_COLS)
                    .eq("id", question_id)
                    .eq("user_id", user_id)
                    .limit(1)
                    .execute()
                )
        if not res.data:
            return None
        row = res.data[0]
        row.setdefault("preferred_language", "en")
        return row

    def update_question(
        self, question_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        updates = dict(fields)
        updates["updated_at"] = _utc_now()
        res = (
            self.client.table("questions")
            .update(updates)
            .eq("id", question_id)
            .eq("user_id", user_id)
            .execute()
        )
        row = res.data[0] if res.data else None
        self._invalidate(user_id=user_id, project_id=row.get("project_id") if row else None)
        return row

    # --- Decisions ---
    def create_decision(
        self,
        project_id: str,
        user_id: str,
        action: str,
        requirement_id: Optional[str] = None,
        previous_value: Optional[str] = None,
        new_value: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "requirement_id": requirement_id,
            "user_id": user_id,
            "action": action,
            "previous_value": previous_value,
            "new_value": new_value,
            "note": note,
        }
        res = self.client.table("decisions").insert(payload).execute()
        self._invalidate(user_id=user_id, project_id=project_id)
        return res.data[0]

    def list_decisions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            res = (
                self.client.table("decisions")
                .select("*")
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .execute()
            )
            return res.data or []

        return self._cached((user_id, project_id, "decisions"), _load)

    # --- Brief Versions ---
    def create_brief_version(
        self,
        project_id: str,
        user_id: str,
        approval_status: str,
        content: Dict[str, Any],
        decision_note: Optional[str] = None,
    ) -> Dict[str, Any]:
        existing = self.get_latest_brief_version(project_id, user_id)
        next_version = (existing["version_number"] + 1) if existing else 1
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "version_number": next_version,
            "approval_status": approval_status,
            "content": content,
            "created_by": user_id,
            "decision_note": decision_note,
        }
        res = self.client.table("brief_versions").insert(payload).execute()
        self._invalidate(user_id=user_id, project_id=project_id)
        return res.data[0]

    def list_brief_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            res = (
                self.client.table("brief_versions")
                .select("*")
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .order("version_number", desc=True)
                .execute()
            )
            return res.data or []

        return self._cached((user_id, project_id, "brief_versions"), _load)

    def get_latest_brief_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        versions = self.list_brief_versions_for_project(project_id, user_id)
        return versions[0] if versions else None

    # --- Audit Logs ---
    def create_audit_log(
        self,
        user_id: str,
        event_type: str,
        summary: str,
        project_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "event_type": event_type,
            "summary": summary,
            "metadata": metadata or {},
        }
        res = self.client.table("audit_logs").insert(payload).execute()
        self._invalidate(user_id=user_id, project_id=project_id)
        return res.data[0]

    def _fetch_project_audit_rows(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            res = (
                self.client.table("audit_logs")
                .select(_AUDIT_COLS)
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .limit(300)
                .execute()
            )
            return res.data or []

        return self._cached((user_id, project_id, "audit_rows"), _load)

    def list_audit_logs_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return [
            row
            for row in self._fetch_project_audit_rows(project_id, user_id)
            if row.get("event_type") not in _INTERNAL_SNAPSHOT_EVENTS
        ]

    @staticmethod
    def _is_missing_table_error(exc: Exception) -> bool:
        msg = str(exc)
        return "PGRST205" in msg or "Could not find the table" in msg or "does not exist" in msg

    @staticmethod
    def _is_missing_schema_error(exc: Exception) -> bool:
        msg = str(exc)
        return (
            "PGRST205" in msg
            or "PGRST204" in msg
            or "42703" in msg
            or "Could not find the" in msg
            or "does not exist" in msg
        )

    # --- Project Scopes ---
    def create_scope_version(
        self,
        project_id: str,
        user_id: str,
        approval_status: str,
        content: Dict[str, Any],
        decision_note: Optional[str] = None,
        approved_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        existing = self.get_latest_scope_version(project_id, user_id)
        next_version = (existing["version_number"] + 1) if existing else 1
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "version_number": next_version,
            "approval_status": approval_status,
            "content": content,
            "decision_note": decision_note,
            "approved_at": approved_at,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snapshot = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="PROJECT_SCOPE_SNAPSHOT",
                summary=f"Scope snapshot v{next_version} ({approval_status})",
                metadata=snapshot,
            )
            return snapshot

        if self._is_schema_missing("table:project_scopes"):
            return _fallback()
        try:
            res = self.client.table("project_scopes").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:project_scopes")
            return _fallback()

    def list_scope_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            def _fallback() -> List[Dict[str, Any]]:
                items = self._list_snapshot_items("PROJECT_SCOPE_SNAPSHOT", project_id=project_id, user_id=user_id)
                items.sort(key=lambda x: int(x.get("version_number", 0)), reverse=True)
                return items

            if self._is_schema_missing("table:project_scopes"):
                return _fallback()
            try:
                res = (
                    self.client.table("project_scopes")
                    .select("*")
                    .eq("project_id", project_id)
                    .eq("user_id", user_id)
                    .order("version_number", desc=True)
                    .execute()
                )
                return res.data or []
            except Exception as exc:
                if not self._is_missing_table_error(exc):
                    raise
                self._mark_schema_missing("table:project_scopes")
                return _fallback()

        return self._cached((user_id, project_id, "scope_versions"), _load)

    def get_latest_scope_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        versions = self.list_scope_versions_for_project(project_id, user_id)
        return versions[0] if versions else None

    # --- Project Proposals ---
    def create_proposal_version(
        self,
        project_id: str,
        user_id: str,
        approval_status: str,
        content: Dict[str, Any],
        scope_version_id: Optional[str] = None,
        decision_note: Optional[str] = None,
        approved_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        existing = self.get_latest_proposal_version(project_id, user_id)
        next_version = (existing["version_number"] + 1) if existing else 1
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "scope_version_id": scope_version_id,
            "version_number": next_version,
            "approval_status": approval_status,
            "content": content,
            "decision_note": decision_note,
            "approved_at": approved_at,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snapshot = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="PROJECT_PROPOSAL_SNAPSHOT",
                summary=f"Proposal snapshot v{next_version} ({approval_status})",
                metadata=snapshot,
            )
            return snapshot

        if self._is_schema_missing("table:project_proposals"):
            return _fallback()
        try:
            res = self.client.table("project_proposals").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:project_proposals")
            return _fallback()

    def list_proposal_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            def _fallback() -> List[Dict[str, Any]]:
                items = self._list_snapshot_items("PROJECT_PROPOSAL_SNAPSHOT", project_id=project_id, user_id=user_id)
                items.sort(key=lambda x: int(x.get("version_number", 0)), reverse=True)
                return items

            if self._is_schema_missing("table:project_proposals"):
                return _fallback()
            try:
                res = (
                    self.client.table("project_proposals")
                    .select("*")
                    .eq("project_id", project_id)
                    .eq("user_id", user_id)
                    .order("version_number", desc=True)
                    .execute()
                )
                return res.data or []
            except Exception as exc:
                if not self._is_missing_table_error(exc):
                    raise
                self._mark_schema_missing("table:project_proposals")
                return _fallback()

        return self._cached((user_id, project_id, "proposal_versions"), _load)

    def get_latest_proposal_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        versions = self.list_proposal_versions_for_project(project_id, user_id)
        return versions[0] if versions else None

    # --- Internal Snapshot Fallback Helper ---
    def _list_snapshot_items(
        self, event_type: str, project_id: Optional[str] = None, user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        if project_id and user_id:
            return [
                r["metadata"]
                for r in self._fetch_project_audit_rows(project_id, user_id)
                if r.get("event_type") == event_type and isinstance(r.get("metadata"), dict)
            ]
        q = self.client.table("audit_logs").select("metadata, created_at").eq("event_type", event_type)
        if project_id:
            q = q.eq("project_id", project_id)
        if user_id:
            q = q.eq("user_id", user_id)
        res = q.order("created_at", desc=True).execute()
        return [r["metadata"] for r in (res.data or []) if isinstance(r.get("metadata"), dict)]

    # --- Client Collaboration Portal ---
    def _opt_list(
        self,
        cache_tag: str,
        table: str,
        project_id: str,
        user_id: str,
        snap_event: str,
        order_col: str = "created_at",
        dedup_by_id: bool = False,
        sort_key: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        def _load() -> List[Dict[str, Any]]:
            def _fallback() -> List[Dict[str, Any]]:
                items = self._list_snapshot_items(snap_event, project_id=project_id, user_id=user_id)
                if dedup_by_id:
                    by_id: Dict[str, Dict[str, Any]] = {}
                    for item in reversed(items):
                        if item.get("id"):
                            by_id[item["id"]] = item
                    items = list(by_id.values())
                sk = sort_key or order_col
                items.sort(
                    key=lambda x: int(x.get(sk, 0)) if sort_key == "version_number" else str(x.get(sk, "")),
                    reverse=True,
                )
                return items

            if self._is_schema_missing(f"table:{table}"):
                return _fallback()
            try:
                res = (
                    self.client.table(table)
                    .select("*")
                    .eq("project_id", project_id)
                    .eq("user_id", user_id)
                    .order(order_col, desc=True)
                    .execute()
                )
                return res.data or []
            except Exception as exc:
                if not self._is_missing_table_error(exc):
                    raise
                self._mark_schema_missing(f"table:{table}")
                return _fallback()

        return self._cached((user_id, project_id, cache_tag), _load)

    def create_share_link(
        self,
        project_id: str,
        user_id: str,
        token_hash: str,
        token_prefix: str,
        client_name: str,
        expires_at: str,
        client_email: Optional[str] = None,
        client_phone: Optional[str] = None,
        preferred_language: str = "en",
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "token_hash": token_hash,
            "token_prefix": token_prefix,
            "client_name": client_name,
            "client_email": client_email,
            "client_phone": client_phone,
            "preferred_language": preferred_language,
            "expires_at": expires_at,
            "revoked_at": None,
            "last_accessed_at": None,
            "access_count": 0,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snap = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_SHARE_LINK_SNAPSHOT",
                summary=token_hash,
                metadata=snap,
            )
            return snap

        if self._is_schema_missing("table:client_share_links"):
            return _fallback()
        try:
            res = self.client.table("client_share_links").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:client_share_links")
            return _fallback()

    def list_share_links_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return self._opt_list(
            "share_links",
            "client_share_links",
            project_id,
            user_id,
            "ROUND3_SHARE_LINK_SNAPSHOT",
            dedup_by_id=True,
        )

    def get_share_link_by_id(self, link_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        def _fallback() -> Optional[Dict[str, Any]]:
            items = self._list_snapshot_items("ROUND3_SHARE_LINK_SNAPSHOT", user_id=user_id)
            for item in items:
                if item.get("id") == link_id:
                    return item
            return None

        if self._is_schema_missing("table:client_share_links"):
            return _fallback()
        try:
            res = (
                self.client.table("client_share_links")
                .select("*")
                .eq("id", link_id)
                .eq("user_id", user_id)
                .limit(1)
                .execute()
            )
            return res.data[0] if res.data else None
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:client_share_links")
            return _fallback()

    def get_share_link_by_token_hash(self, token_hash: str) -> Optional[Dict[str, Any]]:
        def _load() -> Optional[Dict[str, Any]]:
            def _fallback() -> Optional[Dict[str, Any]]:
                res = (
                    self.client.table("audit_logs")
                    .select("metadata, created_at")
                    .eq("event_type", "ROUND3_SHARE_LINK_SNAPSHOT")
                    .eq("summary", token_hash)
                    .order("created_at", desc=True)
                    .limit(1)
                    .execute()
                )
                return res.data[0]["metadata"] if res.data else None

            if self._is_schema_missing("table:client_share_links"):
                return _fallback()
            try:
                res = (
                    self.client.table("client_share_links")
                    .select("*")
                    .eq("token_hash", token_hash)
                    .limit(1)
                    .execute()
                )
                return res.data[0] if res.data else None
            except Exception as exc:
                if not self._is_missing_table_error(exc):
                    raise
                self._mark_schema_missing("table:client_share_links")
                return _fallback()

        return self._cached(("*", "*", "share_token", token_hash), _load)

    def update_share_link(self, link_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        self._invalidate()

        def _fallback() -> Optional[Dict[str, Any]]:
            items = self._list_snapshot_items("ROUND3_SHARE_LINK_SNAPSHOT")
            for item in items:
                if item.get("id") == link_id:
                    updated = {**item, **fields}
                    self.create_audit_log(
                        user_id=updated["user_id"],
                        project_id=updated["project_id"],
                        event_type="ROUND3_SHARE_LINK_SNAPSHOT",
                        summary=updated["token_hash"],
                        metadata=updated,
                    )
                    return updated
            return None

        if self._is_schema_missing("table:client_share_links"):
            return _fallback()
        try:
            res = self.client.table("client_share_links").update(fields).eq("id", link_id).execute()
            return res.data[0] if res.data else None
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:client_share_links")
            return _fallback()

    def create_client_response(
        self,
        project_id: str,
        user_id: str,
        share_link_id: Optional[str],
        question_id: Optional[str],
        requirement_id: Optional[str],
        client_name: str,
        response_text: str,
        response_language: str = "en",
        additional_notes: Optional[str] = None,
        revalidation_summary: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "share_link_id": share_link_id,
            "user_id": user_id,
            "question_id": question_id,
            "requirement_id": requirement_id,
            "client_name": client_name,
            "response_text": response_text,
            "response_language": response_language,
            "additional_notes": additional_notes,
            "revalidation_summary": revalidation_summary or {},
            "review_status": "PENDING_OWNER_REVIEW",
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snap = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_CLIENT_RESPONSE_SNAPSHOT",
                summary=payload["id"],
                metadata=snap,
            )
            return snap

        if self._is_schema_missing("table:client_responses"):
            return _fallback()
        try:
            res = self.client.table("client_responses").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:client_responses")
            return _fallback()

    def list_client_responses_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return self._opt_list(
            "client_responses",
            "client_responses",
            project_id,
            user_id,
            "ROUND3_CLIENT_RESPONSE_SNAPSHOT",
            dedup_by_id=True,
        )

    def update_client_response(
        self, response_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        self._invalidate(user_id=user_id)

        def _fallback() -> Optional[Dict[str, Any]]:
            items = self._list_snapshot_items("ROUND3_CLIENT_RESPONSE_SNAPSHOT", user_id=user_id)
            for item in items:
                if item.get("id") == response_id:
                    updated = {**item, **fields}
                    self.create_audit_log(
                        user_id=user_id,
                        project_id=updated["project_id"],
                        event_type="ROUND3_CLIENT_RESPONSE_SNAPSHOT",
                        summary=response_id,
                        metadata=updated,
                    )
                    return updated
            return None

        if self._is_schema_missing("table:client_responses"):
            return _fallback()
        try:
            res = (
                self.client.table("client_responses")
                .update(fields)
                .eq("id", response_id)
                .eq("user_id", user_id)
                .execute()
            )
            return res.data[0] if res.data else None
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:client_responses")
            return _fallback()

    def create_client_approval(
        self,
        project_id: str,
        user_id: str,
        share_link_id: Optional[str],
        artifact_type: str,
        artifact_version_id: Optional[str],
        version_number: Optional[int],
        decision: str,
        client_name: str,
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "share_link_id": share_link_id,
            "user_id": user_id,
            "artifact_type": artifact_type,
            "artifact_version_id": artifact_version_id,
            "version_number": version_number,
            "decision": decision,
            "client_name": client_name,
            "comment": comment,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snap = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_CLIENT_APPROVAL_SNAPSHOT",
                summary=f"{artifact_type}:{decision}",
                metadata=snap,
            )
            return snap

        if self._is_schema_missing("table:client_approvals"):
            return _fallback()
        try:
            res = self.client.table("client_approvals").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:client_approvals")
            return _fallback()

    def list_client_approvals_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return self._opt_list(
            "client_approvals",
            "client_approvals",
            project_id,
            user_id,
            "ROUND3_CLIENT_APPROVAL_SNAPSHOT",
        )

    # --- Requirement Versions, Reviewer Comments & Impact Records ---
    def create_requirement_version(
        self,
        project_id: str,
        user_id: str,
        trigger_event: str,
        requirements_snapshot: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        existing = self.list_requirement_versions_for_project(project_id, user_id)
        next_v = (max(int(v.get("version_number", 0)) for v in existing) + 1) if existing else 1
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "version_number": next_v,
            "trigger_event": trigger_event,
            "requirements_snapshot": requirements_snapshot,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snap = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_REQ_VERSION_SNAPSHOT",
                summary=f"v{next_v}",
                metadata=snap,
            )
            return snap

        if self._is_schema_missing("table:requirement_versions"):
            return _fallback()
        try:
            res = self.client.table("requirement_versions").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:requirement_versions")
            return _fallback()

    def list_requirement_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return self._opt_list(
            "req_versions",
            "requirement_versions",
            project_id,
            user_id,
            "ROUND3_REQ_VERSION_SNAPSHOT",
            order_col="version_number",
            sort_key="version_number",
        )

    def create_reviewer_comment(
        self,
        project_id: str,
        requirement_id: str,
        user_id: str,
        author_name: str,
        comment_text: str,
        source_quote: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "requirement_id": requirement_id,
            "user_id": user_id,
            "author_name": author_name,
            "comment_text": comment_text,
            "source_quote": source_quote,
            "status": "OPEN",
            "resolved_at": None,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snap = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_REVIEWER_COMMENT_SNAPSHOT",
                summary=payload["id"],
                metadata=snap,
            )
            return snap

        if self._is_schema_missing("table:reviewer_comments"):
            return _fallback()
        try:
            res = self.client.table("reviewer_comments").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:reviewer_comments")
            return _fallback()

    def list_reviewer_comments_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return self._opt_list(
            "reviewer_comments",
            "reviewer_comments",
            project_id,
            user_id,
            "ROUND3_REVIEWER_COMMENT_SNAPSHOT",
            dedup_by_id=True,
        )

    def update_reviewer_comment(
        self, comment_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        self._invalidate(user_id=user_id)

        def _fallback() -> Optional[Dict[str, Any]]:
            items = self._list_snapshot_items("ROUND3_REVIEWER_COMMENT_SNAPSHOT", user_id=user_id)
            for item in items:
                if item.get("id") == comment_id:
                    updated = {**item, **fields}
                    self.create_audit_log(
                        user_id=user_id,
                        project_id=updated["project_id"],
                        event_type="ROUND3_REVIEWER_COMMENT_SNAPSHOT",
                        summary=comment_id,
                        metadata=updated,
                    )
                    return updated
            return None

        if self._is_schema_missing("table:reviewer_comments"):
            return _fallback()
        try:
            res = (
                self.client.table("reviewer_comments")
                .update(fields)
                .eq("id", comment_id)
                .eq("user_id", user_id)
                .execute()
            )
            return res.data[0] if res.data else None
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:reviewer_comments")
            return _fallback()

    def create_change_impact_record(
        self,
        project_id: str,
        user_id: str,
        from_version: Optional[int],
        to_version: Optional[int],
        baseline_request_text: str,
        updated_request_text: str,
        summary: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "from_version": from_version,
            "to_version": to_version,
            "baseline_request_text": baseline_request_text,
            "updated_request_text": updated_request_text,
            "summary": summary,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snap = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_IMPACT_RECORD_SNAPSHOT",
                summary=payload["id"],
                metadata=snap,
            )
            return snap

        if self._is_schema_missing("table:change_impact_records"):
            return _fallback()
        try:
            res = self.client.table("change_impact_records").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:change_impact_records")
            return _fallback()

    def list_change_impact_records_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return self._opt_list(
            "impact_records",
            "change_impact_records",
            project_id,
            user_id,
            "ROUND3_IMPACT_RECORD_SNAPSHOT",
        )

    # --- Notifications & Communication Logs ---
    def get_notification_preferences(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        def _load() -> Optional[Dict[str, Any]]:
            def _fallback() -> Optional[Dict[str, Any]]:
                items = self._list_snapshot_items("ROUND3_NOTIF_PREF_SNAPSHOT", project_id=project_id, user_id=user_id)
                return items[0] if items else None

            if self._is_schema_missing("table:notification_preferences"):
                return _fallback()
            try:
                res = (
                    self.client.table("notification_preferences")
                    .select("*")
                    .eq("project_id", project_id)
                    .eq("user_id", user_id)
                    .limit(1)
                    .execute()
                )
                return res.data[0] if res.data else None
            except Exception as exc:
                if not self._is_missing_table_error(exc):
                    raise
                self._mark_schema_missing("table:notification_preferences")
                return _fallback()

        return self._cached((user_id, project_id, "notif_prefs"), _load)

    def upsert_notification_preferences(
        self, project_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        existing = self.get_notification_preferences(project_id, user_id)
        merged = {
            "id": existing["id"] if existing and existing.get("id") else str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "client_email": fields.get("client_email", existing.get("client_email") if existing else None),
            "client_whatsapp": fields.get("client_whatsapp", existing.get("client_whatsapp") if existing else None),
            "email_enabled": bool(fields.get("email_enabled", existing.get("email_enabled") if existing else True)),
            "whatsapp_enabled": bool(fields.get("whatsapp_enabled", existing.get("whatsapp_enabled") if existing else False)),
            "whatsapp_consent": bool(fields.get("whatsapp_consent", existing.get("whatsapp_consent") if existing else False)),
            "reminder_hours": int(fields.get("reminder_hours", existing.get("reminder_hours") if existing else 24)),
            "last_reminded_at": fields.get("last_reminded_at", existing.get("last_reminded_at") if existing else None),
            "updated_at": _utc_now(),
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_NOTIF_PREF_SNAPSHOT",
                summary=project_id,
                metadata=merged,
            )
            return merged

        if self._is_schema_missing("table:notification_preferences"):
            return _fallback()
        try:
            if existing:
                res = (
                    self.client.table("notification_preferences")
                    .update(merged)
                    .eq("project_id", project_id)
                    .eq("user_id", user_id)
                    .execute()
                )
            else:
                res = self.client.table("notification_preferences").insert(merged).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:notification_preferences")
            return _fallback()

    def create_communication_log(
        self,
        project_id: str,
        user_id: str,
        channel: str,
        event_type: str,
        recipient: str,
        subject: Optional[str],
        message_body: str,
        portal_url: Optional[str],
        status: str,
        provider_message_id: Optional[str] = None,
        dedup_key: Optional[str] = None,
        retry_count: int = 0,
        error_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "user_id": user_id,
            "channel": channel,
            "event_type": event_type,
            "recipient": recipient,
            "subject": subject,
            "message_body": message_body,
            "portal_url": portal_url,
            "status": status,
            "provider_message_id": provider_message_id,
            "dedup_key": dedup_key,
            "retry_count": retry_count,
            "error_message": error_message,
        }
        self._invalidate(user_id=user_id, project_id=project_id)

        def _fallback() -> Dict[str, Any]:
            snap = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="ROUND3_COMM_LOG_SNAPSHOT",
                summary=payload["id"],
                metadata=snap,
            )
            return snap

        if self._is_schema_missing("table:communication_logs"):
            return _fallback()
        try:
            res = self.client.table("communication_logs").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            self._mark_schema_missing("table:communication_logs")
            return _fallback()

    def list_communication_logs_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        return self._opt_list(
            "comm_logs",
            "communication_logs",
            project_id,
            user_id,
            "ROUND3_COMM_LOG_SNAPSHOT",
        )
