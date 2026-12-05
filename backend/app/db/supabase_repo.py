import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from supabase import Client, ClientOptions, create_client

from app.db.base import DatabaseRepository

_USER_COLS = "id, email, full_name, created_at, updated_at"
_PROJECT_COLS = (
    "id, user_id, title, raw_request, normalized_request, status, "
    "completeness_score, completeness_breakdown, last_error, created_at, updated_at"
)
_DOC_COLS = "id, project_id, user_id, filename, file_type, file_size_bytes, extracted_text, created_at"
_REQ_COLS = (
    "id, project_id, user_id, code, title, description, category, status, "
    "human_review_status, confidence_score, source_evidence, source_span, "
    "classification_reason, suggested_clarification, is_inferred, needs_human_review, "
    "validation_flags, depends_on, conflict_with, created_at, updated_at"
)
_QUESTION_COLS = (
    "id, project_id, user_id, requirement_id, related_requirement_code, "
    "question_text, priority, impact_dimensions, explanation, suggested_options, "
    "user_answer, status, created_at, updated_at"
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SupabaseRepository(DatabaseRepository):
    """Supabase PostgreSQL repository using server-side service client with explicit user_id ownership guards."""

    def __init__(self, supabase_url: str, service_role_key: str, anon_key: str = "") -> None:
        self.supabase_url = supabase_url
        self.service_role_key = service_role_key
        self.anon_key = anon_key
        opts = ClientOptions(auto_refresh_token=False, persist_session=False)
        self.client: Client = create_client(supabase_url, service_role_key, options=opts)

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
        return res.data[0]

    def list_projects_for_user(
        self, user_id: str, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        res = (
            self.client.table("projects")
            .select(_PROJECT_COLS)
            .eq("user_id", user_id)
            .order("updated_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        return res.data or []

    def list_project_summary_aggregates(
        self, user_id: str, project_ids: List[str]
    ) -> Dict[str, Dict[str, Any]]:
        agg: Dict[str, Dict[str, Any]] = {
            pid: {
                "requirement_counts": {"CONFIRMED": 0, "MISSING": 0, "AMBIGUOUS": 0, "CONFLICTING": 0},
                "open_questions_count": 0,
                "latest_brief_version": None,
            }
            for pid in project_ids
        }
        if not project_ids:
            return agg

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

        with ThreadPoolExecutor(max_workers=3) as pool:
            f_reqs = pool.submit(_fetch_reqs)
            f_qs = pool.submit(_fetch_qs)
            f_briefs = pool.submit(_fetch_briefs)
            reqs_rows = f_reqs.result()
            qs_rows = f_qs.result()
            brief_rows = f_briefs.result()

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

    def get_project_for_user(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("projects")
            .select(_PROJECT_COLS)
            .eq("id", project_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def update_project(
        self, project_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        updates = dict(fields)
        updates["updated_at"] = _utc_now()
        res = (
            self.client.table("projects")
            .update(updates)
            .eq("id", project_id)
            .eq("user_id", user_id)
            .execute()
        )
        return res.data[0] if res.data else None

    def delete_project(self, project_id: str, user_id: str) -> bool:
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
        return res.data[0]

    def list_documents_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        res = (
            self.client.table("documents")
            .select(_DOC_COLS)
            .eq("project_id", project_id)
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []

    # --- Requirements ---
    def replace_requirements_for_project(
        self,
        project_id: str,
        user_id: str,
        requirements: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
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
                    **({"embedding": req["embedding"]} if req.get("embedding") is not None else {}),
                }
            )
        res = self.client.table("requirements").insert(rows).execute()
        return res.data or []

    def list_requirements_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        res = (
            self.client.table("requirements")
            .select(_REQ_COLS)
            .eq("project_id", project_id)
            .eq("user_id", user_id)
            .order("code")
            .execute()
        )
        return res.data or []

    def get_requirement_for_user(self, requirement_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("requirements")
            .select(_REQ_COLS)
            .eq("id", requirement_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def update_requirement(
        self, requirement_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        updates = dict(fields)
        updates["updated_at"] = _utc_now()
        res = (
            self.client.table("requirements")
            .update(updates)
            .eq("id", requirement_id)
            .eq("user_id", user_id)
            .execute()
        )
        return res.data[0] if res.data else None

    # --- Questions ---
    def replace_questions_for_project(
        self,
        project_id: str,
        user_id: str,
        questions: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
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
                }
            )
        res = self.client.table("questions").insert(rows).execute()
        return res.data or []

    def list_questions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        res = (
            self.client.table("questions")
            .select(_QUESTION_COLS)
            .eq("project_id", project_id)
            .eq("user_id", user_id)
            .order("created_at")
            .execute()
        )
        return res.data or []

    def get_question_for_user(self, question_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("questions")
            .select(_QUESTION_COLS)
            .eq("id", question_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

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
        return res.data[0] if res.data else None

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
        return res.data[0]

    def list_decisions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        res = (
            self.client.table("decisions")
            .select("*")
            .eq("project_id", project_id)
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []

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
        return res.data[0]

    def list_brief_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        res = (
            self.client.table("brief_versions")
            .select("*")
            .eq("project_id", project_id)
            .eq("user_id", user_id)
            .order("version_number", desc=True)
            .execute()
        )
        return res.data or []

    def get_latest_brief_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("brief_versions")
            .select("*")
            .eq("project_id", project_id)
            .eq("user_id", user_id)
            .order("version_number", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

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
        return res.data[0]

    def list_audit_logs_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        res = (
            self.client.table("audit_logs")
            .select("*")
            .eq("project_id", project_id)
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return [
            row
            for row in (res.data or [])
            if row.get("event_type") not in ("PROJECT_SCOPE_SNAPSHOT", "PROJECT_PROPOSAL_SNAPSHOT")
        ]

    @staticmethod
    def _is_missing_table_error(exc: Exception) -> bool:
        msg = str(exc)
        return "PGRST205" in msg or "Could not find the table" in msg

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
        try:
            res = self.client.table("project_scopes").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            snapshot = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="PROJECT_SCOPE_SNAPSHOT",
                summary=f"Scope snapshot v{next_version} ({approval_status})",
                metadata=snapshot,
            )
            return snapshot

    def list_scope_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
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
            res = (
                self.client.table("audit_logs")
                .select("metadata, created_at")
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .eq("event_type", "PROJECT_SCOPE_SNAPSHOT")
                .order("created_at", desc=True)
                .execute()
            )
            items = [r["metadata"] for r in (res.data or []) if isinstance(r.get("metadata"), dict)]
            items.sort(key=lambda x: int(x.get("version_number", 0)), reverse=True)
            return items

    def get_latest_scope_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        try:
            res = (
                self.client.table("project_scopes")
                .select("*")
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .order("version_number", desc=True)
                .limit(1)
                .execute()
            )
            return res.data[0] if res.data else None
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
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
        try:
            res = self.client.table("project_proposals").insert(payload).execute()
            return res.data[0]
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            snapshot = {**payload, "created_at": _utc_now()}
            self.create_audit_log(
                user_id=user_id,
                project_id=project_id,
                event_type="PROJECT_PROPOSAL_SNAPSHOT",
                summary=f"Proposal snapshot v{next_version} ({approval_status})",
                metadata=snapshot,
            )
            return snapshot

    def list_proposal_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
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
            res = (
                self.client.table("audit_logs")
                .select("metadata, created_at")
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .eq("event_type", "PROJECT_PROPOSAL_SNAPSHOT")
                .order("created_at", desc=True)
                .execute()
            )
            items = [r["metadata"] for r in (res.data or []) if isinstance(r.get("metadata"), dict)]
            items.sort(key=lambda x: int(x.get("version_number", 0)), reverse=True)
            return items

    def get_latest_proposal_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        try:
            res = (
                self.client.table("project_proposals")
                .select("*")
                .eq("project_id", project_id)
                .eq("user_id", user_id)
                .order("version_number", desc=True)
                .limit(1)
                .execute()
            )
            return res.data[0] if res.data else None
        except Exception as exc:
            if not self._is_missing_table_error(exc):
                raise
            versions = self.list_proposal_versions_for_project(project_id, user_id)
            return versions[0] if versions else None
