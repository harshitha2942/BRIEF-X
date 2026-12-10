import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.db.base import DatabaseRepository


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_dumps(value: Any) -> str:
    return json.dumps(value if value is not None else [])


def _json_loads(value: Optional[str], default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


class SQLiteRepository(DatabaseRepository):
    """Thread-safe local SQLite repository mirroring the PostgreSQL relational schema."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        db_dir = os.path.dirname(os.path.abspath(db_path))
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL DEFAULT '',
                    password_hash TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    raw_request TEXT NOT NULL,
                    normalized_request TEXT,
                    status TEXT NOT NULL DEFAULT 'DRAFT',
                    completeness_score REAL NOT NULL DEFAULT 0.0,
                    completeness_breakdown TEXT NOT NULL DEFAULT '{}',
                    last_error TEXT,
                    detected_language TEXT NOT NULL DEFAULT 'en',
                    language_confidence REAL NOT NULL DEFAULT 1.0,
                    preferred_client_language TEXT NOT NULL DEFAULT 'en',
                    language_metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    file_size_bytes INTEGER NOT NULL,
                    extracted_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS requirements (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    code TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT NOT NULL,
                    status TEXT NOT NULL,
                    human_review_status TEXT NOT NULL DEFAULT 'PENDING',
                    confidence_score REAL NOT NULL,
                    source_evidence TEXT,
                    source_span TEXT,
                    classification_reason TEXT NOT NULL,
                    suggested_clarification TEXT,
                    is_inferred INTEGER NOT NULL DEFAULT 0,
                    needs_human_review INTEGER NOT NULL DEFAULT 0,
                    validation_flags TEXT NOT NULL DEFAULT '[]',
                    depends_on TEXT NOT NULL DEFAULT '[]',
                    conflict_with TEXT NOT NULL DEFAULT '[]',
                    original_text TEXT,
                    original_language TEXT NOT NULL DEFAULT 'en',
                    language_confidence REAL NOT NULL DEFAULT 1.0,
                    english_interpretation TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE (project_id, code)
                );

                CREATE TABLE IF NOT EXISTS questions (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    requirement_id TEXT REFERENCES requirements(id) ON DELETE SET NULL,
                    related_requirement_code TEXT,
                    question_text TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    impact_dimensions TEXT NOT NULL DEFAULT '[]',
                    explanation TEXT NOT NULL,
                    suggested_options TEXT NOT NULL DEFAULT '[]',
                    user_answer TEXT,
                    status TEXT NOT NULL DEFAULT 'OPEN',
                    preferred_language TEXT NOT NULL DEFAULT 'en',
                    question_text_en TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS decisions (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    requirement_id TEXT REFERENCES requirements(id) ON DELETE SET NULL,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    action TEXT NOT NULL,
                    previous_value TEXT,
                    new_value TEXT,
                    note TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS brief_versions (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    version_number INTEGER NOT NULL,
                    approval_status TEXT NOT NULL DEFAULT 'DRAFT',
                    content TEXT NOT NULL,
                    created_by TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    decision_note TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE (project_id, version_number)
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id TEXT PRIMARY KEY,
                    project_id TEXT REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    event_type TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS project_scopes (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    version_number INTEGER NOT NULL,
                    approval_status TEXT NOT NULL DEFAULT 'DRAFT',
                    content TEXT NOT NULL,
                    decision_note TEXT,
                    approved_at TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE (project_id, version_number)
                );

                CREATE TABLE IF NOT EXISTS project_proposals (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    scope_version_id TEXT REFERENCES project_scopes(id) ON DELETE SET NULL,
                    version_number INTEGER NOT NULL,
                    approval_status TEXT NOT NULL DEFAULT 'DRAFT',
                    content TEXT NOT NULL,
                    decision_note TEXT,
                    approved_at TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE (project_id, version_number)
                );

                CREATE TABLE IF NOT EXISTS client_share_links (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    token_hash TEXT NOT NULL UNIQUE,
                    token_prefix TEXT NOT NULL DEFAULT '',
                    client_name TEXT NOT NULL DEFAULT '',
                    client_email TEXT,
                    client_phone TEXT,
                    preferred_language TEXT NOT NULL DEFAULT 'en',
                    expires_at TEXT NOT NULL,
                    revoked_at TEXT,
                    last_accessed_at TEXT,
                    access_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS client_responses (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    share_link_id TEXT REFERENCES client_share_links(id) ON DELETE SET NULL,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    question_id TEXT REFERENCES questions(id) ON DELETE SET NULL,
                    requirement_id TEXT REFERENCES requirements(id) ON DELETE SET NULL,
                    client_name TEXT NOT NULL DEFAULT '',
                    response_text TEXT NOT NULL,
                    response_language TEXT NOT NULL DEFAULT 'en',
                    additional_notes TEXT,
                    revalidation_summary TEXT NOT NULL DEFAULT '{}',
                    review_status TEXT NOT NULL DEFAULT 'PENDING_OWNER_REVIEW',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS client_approvals (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    share_link_id TEXT REFERENCES client_share_links(id) ON DELETE SET NULL,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    artifact_type TEXT NOT NULL,
                    artifact_version_id TEXT,
                    version_number INTEGER,
                    decision TEXT NOT NULL,
                    client_name TEXT NOT NULL DEFAULT '',
                    comment TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS requirement_versions (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    version_number INTEGER NOT NULL,
                    trigger_event TEXT NOT NULL DEFAULT 'ANALYSIS',
                    requirements_snapshot TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    UNIQUE (project_id, version_number)
                );

                CREATE TABLE IF NOT EXISTS reviewer_comments (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    requirement_id TEXT REFERENCES requirements(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    author_name TEXT NOT NULL DEFAULT '',
                    comment_text TEXT NOT NULL,
                    source_quote TEXT,
                    status TEXT NOT NULL DEFAULT 'OPEN',
                    resolved_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS change_impact_records (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    from_version INTEGER,
                    to_version INTEGER,
                    baseline_request_text TEXT NOT NULL,
                    updated_request_text TEXT NOT NULL,
                    summary TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS notification_preferences (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    client_email TEXT,
                    client_whatsapp TEXT,
                    email_enabled INTEGER NOT NULL DEFAULT 1,
                    whatsapp_enabled INTEGER NOT NULL DEFAULT 0,
                    whatsapp_consent INTEGER NOT NULL DEFAULT 0,
                    reminder_hours INTEGER NOT NULL DEFAULT 24,
                    last_reminded_at TEXT,
                    updated_at TEXT NOT NULL,
                    UNIQUE (project_id)
                );

                CREATE TABLE IF NOT EXISTS communication_logs (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    channel TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    recipient TEXT NOT NULL DEFAULT '',
                    subject TEXT,
                    message_body TEXT NOT NULL,
                    portal_url TEXT,
                    status TEXT NOT NULL,
                    provider_message_id TEXT,
                    dedup_key TEXT,
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            # Safely backfill new columns on existing local SQLite databases
            existing_proj_cols = {r[1] for r in conn.execute("PRAGMA table_info(projects)").fetchall()}
            for col_sql in (
                "ALTER TABLE projects ADD COLUMN detected_language TEXT NOT NULL DEFAULT 'en'",
                "ALTER TABLE projects ADD COLUMN language_confidence REAL NOT NULL DEFAULT 1.0",
                "ALTER TABLE projects ADD COLUMN preferred_client_language TEXT NOT NULL DEFAULT 'en'",
                "ALTER TABLE projects ADD COLUMN language_metadata TEXT NOT NULL DEFAULT '{}'",
            ):
                col_name = col_sql.split()[5]
                if col_name not in existing_proj_cols:
                    conn.execute(col_sql)
            existing_req_cols = {r[1] for r in conn.execute("PRAGMA table_info(requirements)").fetchall()}
            for col_sql in (
                "ALTER TABLE requirements ADD COLUMN original_text TEXT",
                "ALTER TABLE requirements ADD COLUMN original_language TEXT NOT NULL DEFAULT 'en'",
                "ALTER TABLE requirements ADD COLUMN language_confidence REAL NOT NULL DEFAULT 1.0",
                "ALTER TABLE requirements ADD COLUMN english_interpretation TEXT",
            ):
                col_name = col_sql.split()[5]
                if col_name not in existing_req_cols:
                    conn.execute(col_sql)
            existing_q_cols = {r[1] for r in conn.execute("PRAGMA table_info(questions)").fetchall()}
            for col_sql in (
                "ALTER TABLE questions ADD COLUMN preferred_language TEXT NOT NULL DEFAULT 'en'",
                "ALTER TABLE questions ADD COLUMN question_text_en TEXT",
            ):
                col_name = col_sql.split()[5]
                if col_name not in existing_q_cols:
                    conn.execute(col_sql)

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["completeness_breakdown"] = _json_loads(d.get("completeness_breakdown"), {})
        d["language_metadata"] = _json_loads(d.get("language_metadata"), {})
        d.setdefault("detected_language", "en")
        d.setdefault("language_confidence", 1.0)
        d.setdefault("preferred_client_language", "en")
        return d

    @staticmethod
    def _row_to_requirement(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["source_span"] = _json_loads(d.get("source_span"), None)
        d["validation_flags"] = _json_loads(d.get("validation_flags"), [])
        d["depends_on"] = _json_loads(d.get("depends_on"), [])
        d["conflict_with"] = _json_loads(d.get("conflict_with"), [])
        d["is_inferred"] = bool(d.get("is_inferred"))
        d["needs_human_review"] = bool(d.get("needs_human_review"))
        return d

    @staticmethod
    def _row_to_question(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["impact_dimensions"] = _json_loads(d.get("impact_dimensions"), [])
        d["suggested_options"] = _json_loads(d.get("suggested_options"), [])
        return d

    @staticmethod
    def _row_to_brief(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["content"] = _json_loads(d.get("content"), {})
        return d

    @staticmethod
    def _row_to_audit(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["metadata"] = _json_loads(d.get("metadata"), {})
        return d

    # --- Users ---
    def create_user(
        self,
        email: str,
        full_name: str,
        password_hash: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        uid = user_id or str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, email, full_name, password_hash, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (uid, email.lower().strip(), full_name.strip(), password_hash, now, now),
            )
            row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            return dict(row)

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email.lower().strip(),)
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    # --- Projects ---
    def create_project(self, user_id: str, title: str, raw_request: str) -> Dict[str, Any]:
        pid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO projects (
                    id, user_id, title, raw_request, status,
                    completeness_score, completeness_breakdown, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'DRAFT', 0.0, '{}', ?, ?)
                """,
                (pid, user_id, title, raw_request, now, now),
            )
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (pid,)).fetchone()
            return self._row_to_project(row)

    def list_projects_for_user(
        self, user_id: str, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM projects WHERE user_id = ? ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (user_id, limit, offset),
            ).fetchall()
            return [self._row_to_project(r) for r in rows]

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
        placeholders = ",".join("?" for _ in project_ids)
        params = [user_id, *project_ids]
        with self._lock, self._connect() as conn:
            for row in conn.execute(
                f"SELECT project_id, status, COUNT(*) AS cnt FROM requirements WHERE user_id = ? AND project_id IN ({placeholders}) GROUP BY project_id, status",
                params,
            ).fetchall():
                pid = row["project_id"]
                st = row["status"]
                if pid in agg and st in agg[pid]["requirement_counts"]:
                    agg[pid]["requirement_counts"][st] = int(row["cnt"])

            for row in conn.execute(
                f"SELECT project_id, COUNT(*) AS cnt FROM questions WHERE user_id = ? AND project_id IN ({placeholders}) AND status = 'OPEN' GROUP BY project_id",
                params,
            ).fetchall():
                pid = row["project_id"]
                if pid in agg:
                    agg[pid]["open_questions_count"] = int(row["cnt"])

            for row in conn.execute(
                f"SELECT project_id, MAX(version_number) AS max_v FROM brief_versions WHERE user_id = ? AND project_id IN ({placeholders}) GROUP BY project_id",
                params,
            ).fetchall():
                pid = row["project_id"]
                if pid in agg:
                    agg[pid]["latest_brief_version"] = int(row["max_v"]) if row["max_v"] is not None else None
        return agg

    def get_project_for_user(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND user_id = ?",
                (project_id, user_id),
            ).fetchone()
            return self._row_to_project(row) if row else None

    def update_project(
        self, project_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "raw_request",
            "normalized_request",
            "status",
            "completeness_score",
            "completeness_breakdown",
            "last_error",
            "detected_language",
            "language_confidence",
            "preferred_client_language",
            "language_metadata",
        }
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_project_for_user(project_id, user_id)
        for json_key in ("completeness_breakdown", "language_metadata"):
            if json_key in updates and not isinstance(updates[json_key], str):
                updates[json_key] = json.dumps(updates[json_key])
        updates["updated_at"] = _utc_now()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [project_id, user_id]
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                f"UPDATE projects SET {set_clause} WHERE id = ? AND user_id = ?",
                values,
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ? AND user_id = ?",
                (project_id, user_id),
            ).fetchone()
            return self._row_to_project(row) if row else None

    def delete_project(self, project_id: str, user_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM projects WHERE id = ? AND user_id = ?",
                (project_id, user_id),
            )
            return cur.rowcount > 0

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
        did = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    id, project_id, user_id, filename, file_type,
                    file_size_bytes, extracted_text, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (did, project_id, user_id, filename, file_type, file_size_bytes, extracted_text, now),
            )
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
            return dict(row)

    def list_documents_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM documents WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # --- Requirements ---
    def replace_requirements_for_project(
        self,
        project_id: str,
        user_id: str,
        requirements: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM requirements WHERE project_id = ? AND user_id = ?",
                (project_id, user_id),
            )
            for req in requirements:
                rid = req.get("id") or str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO requirements (
                        id, project_id, user_id, code, title, description,
                        category, status, human_review_status, confidence_score,
                        source_evidence, source_span, classification_reason,
                        suggested_clarification, is_inferred, needs_human_review,
                        validation_flags, depends_on, conflict_with,
                        original_text, original_language, language_confidence,
                        english_interpretation, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        rid,
                        project_id,
                        user_id,
                        req["code"],
                        req["title"],
                        req["description"],
                        req["category"],
                        req["status"],
                        req.get("human_review_status", "PENDING"),
                        float(req["confidence_score"]),
                        req.get("source_evidence"),
                        json.dumps(req["source_span"]) if req.get("source_span") else None,
                        req["classification_reason"],
                        req.get("suggested_clarification"),
                        1 if req.get("is_inferred") else 0,
                        1 if req.get("needs_human_review") else 0,
                        _json_dumps(req.get("validation_flags", [])),
                        _json_dumps(req.get("depends_on", [])),
                        _json_dumps(req.get("conflict_with", [])),
                        req.get("original_text"),
                        req.get("original_language", "en"),
                        float(req.get("language_confidence", 1.0)),
                        req.get("english_interpretation"),
                        now,
                        now,
                    ),
                )
            rows = conn.execute(
                "SELECT * FROM requirements WHERE project_id = ? AND user_id = ? ORDER BY code ASC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_requirement(r) for r in rows]

    def list_requirements_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM requirements WHERE project_id = ? AND user_id = ? ORDER BY code ASC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_requirement(r) for r in rows]

    def get_requirement_for_user(self, requirement_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM requirements WHERE id = ? AND user_id = ?",
                (requirement_id, user_id),
            ).fetchone()
            return self._row_to_requirement(row) if row else None

    def update_requirement(
        self, requirement_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {
            "title",
            "description",
            "status",
            "human_review_status",
            "confidence_score",
            "source_evidence",
            "source_span",
            "classification_reason",
            "suggested_clarification",
            "is_inferred",
            "needs_human_review",
            "validation_flags",
            "depends_on",
            "conflict_with",
            "original_text",
            "original_language",
            "language_confidence",
            "english_interpretation",
        }
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_requirement_for_user(requirement_id, user_id)
        for json_key in ("source_span", "validation_flags", "depends_on", "conflict_with"):
            if json_key in updates and not isinstance(updates[json_key], str):
                updates[json_key] = json.dumps(updates[json_key]) if updates[json_key] is not None else None
        for bool_key in ("is_inferred", "needs_human_review"):
            if bool_key in updates:
                updates[bool_key] = 1 if updates[bool_key] else 0
        updates["updated_at"] = _utc_now()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [requirement_id, user_id]
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                f"UPDATE requirements SET {set_clause} WHERE id = ? AND user_id = ?",
                values,
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM requirements WHERE id = ? AND user_id = ?",
                (requirement_id, user_id),
            ).fetchone()
            return self._row_to_requirement(row) if row else None

    # --- Questions ---
    def replace_questions_for_project(
        self,
        project_id: str,
        user_id: str,
        questions: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM questions WHERE project_id = ? AND user_id = ?",
                (project_id, user_id),
            )
            for q in questions:
                qid = q.get("id") or str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO questions (
                        id, project_id, user_id, requirement_id, related_requirement_code,
                        question_text, priority, impact_dimensions, explanation,
                        suggested_options, user_answer, status,
                        preferred_language, question_text_en, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        qid,
                        project_id,
                        user_id,
                        q.get("requirement_id"),
                        q.get("related_requirement_code"),
                        q["question_text"],
                        q["priority"],
                        _json_dumps(q.get("impact_dimensions", [])),
                        q["explanation"],
                        _json_dumps(q.get("suggested_options", [])),
                        q.get("user_answer"),
                        q.get("status", "OPEN"),
                        q.get("preferred_language", "en"),
                        q.get("question_text_en"),
                        now,
                        now,
                    ),
                )
            rows = conn.execute(
                "SELECT * FROM questions WHERE project_id = ? AND user_id = ? ORDER BY created_at ASC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_question(r) for r in rows]

    def list_questions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM questions WHERE project_id = ? AND user_id = ? ORDER BY created_at ASC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_question(r) for r in rows]

    def get_question_for_user(self, question_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM questions WHERE id = ? AND user_id = ?",
                (question_id, user_id),
            ).fetchone()
            return self._row_to_question(row) if row else None

    def update_question(
        self, question_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"user_answer", "status", "priority"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_question_for_user(question_id, user_id)
        updates["updated_at"] = _utc_now()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [question_id, user_id]
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                f"UPDATE questions SET {set_clause} WHERE id = ? AND user_id = ?",
                values,
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM questions WHERE id = ? AND user_id = ?",
                (question_id, user_id),
            ).fetchone()
            return self._row_to_question(row) if row else None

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
        did = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO decisions (
                    id, project_id, requirement_id, user_id, action,
                    previous_value, new_value, note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (did, project_id, requirement_id, user_id, action, previous_value, new_value, note, now),
            )
            row = conn.execute("SELECT * FROM decisions WHERE id = ?", (did,)).fetchone()
            return dict(row)

    def list_decisions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM decisions WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # --- Brief Versions ---
    def create_brief_version(
        self,
        project_id: str,
        user_id: str,
        approval_status: str,
        content: Dict[str, Any],
        decision_note: Optional[str] = None,
    ) -> Dict[str, Any]:
        bid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(version_number), 0) AS max_v FROM brief_versions WHERE project_id = ? AND user_id = ?",
                (project_id, user_id),
            ).fetchone()
            next_version = int(row["max_v"]) + 1
            conn.execute(
                """
                INSERT INTO brief_versions (
                    id, project_id, user_id, version_number, approval_status,
                    content, created_by, decision_note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    bid,
                    project_id,
                    user_id,
                    next_version,
                    approval_status,
                    json.dumps(content),
                    user_id,
                    decision_note,
                    now,
                ),
            )
            created = conn.execute("SELECT * FROM brief_versions WHERE id = ?", (bid,)).fetchone()
            return self._row_to_brief(created)

    def list_brief_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM brief_versions WHERE project_id = ? AND user_id = ? ORDER BY version_number DESC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_brief(r) for r in rows]

    def get_latest_brief_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM brief_versions WHERE project_id = ? AND user_id = ? ORDER BY version_number DESC LIMIT 1",
                (project_id, user_id),
            ).fetchone()
            return self._row_to_brief(row) if row else None

    # --- Audit Logs ---
    def create_audit_log(
        self,
        user_id: str,
        event_type: str,
        summary: str,
        project_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        aid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (id, project_id, user_id, event_type, summary, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (aid, project_id, user_id, event_type, summary, json.dumps(metadata or {}), now),
            )
            row = conn.execute("SELECT * FROM audit_logs WHERE id = ?", (aid,)).fetchone()
            return self._row_to_audit(row)

    def list_audit_logs_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_logs WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_audit(r) for r in rows]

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
        sid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(version_number), 0) AS max_v FROM project_scopes WHERE project_id = ? AND user_id = ?",
                (project_id, user_id),
            ).fetchone()
            next_version = int(row["max_v"]) + 1
            conn.execute(
                """
                INSERT INTO project_scopes (
                    id, project_id, user_id, version_number, approval_status,
                    content, decision_note, approved_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (sid, project_id, user_id, next_version, approval_status, json.dumps(content), decision_note, approved_at, now),
            )
            created = conn.execute("SELECT * FROM project_scopes WHERE id = ?", (sid,)).fetchone()
            return self._row_to_brief(created)

    def list_scope_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM project_scopes WHERE project_id = ? AND user_id = ? ORDER BY version_number DESC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_brief(r) for r in rows]

    def get_latest_scope_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM project_scopes WHERE project_id = ? AND user_id = ? ORDER BY version_number DESC LIMIT 1",
                (project_id, user_id),
            ).fetchone()
            return self._row_to_brief(row) if row else None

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
        pid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(version_number), 0) AS max_v FROM project_proposals WHERE project_id = ? AND user_id = ?",
                (project_id, user_id),
            ).fetchone()
            next_version = int(row["max_v"]) + 1
            conn.execute(
                """
                INSERT INTO project_proposals (
                    id, project_id, user_id, scope_version_id, version_number,
                    approval_status, content, decision_note, approved_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (pid, project_id, user_id, scope_version_id, next_version, approval_status, json.dumps(content), decision_note, approved_at, now),
            )
            created = conn.execute("SELECT * FROM project_proposals WHERE id = ?", (pid,)).fetchone()
            return self._row_to_brief(created)

    def list_proposal_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM project_proposals WHERE project_id = ? AND user_id = ? ORDER BY version_number DESC",
                (project_id, user_id),
            ).fetchall()
            return [self._row_to_brief(r) for r in rows]

    def get_latest_proposal_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM project_proposals WHERE project_id = ? AND user_id = ? ORDER BY version_number DESC LIMIT 1",
                (project_id, user_id),
            ).fetchone()
            return self._row_to_brief(row) if row else None

    # --- Client Collaboration Portal ---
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
        lid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO client_share_links (
                    id, project_id, user_id, token_hash, token_prefix, client_name,
                    client_email, client_phone, preferred_language, expires_at,
                    access_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (lid, project_id, user_id, token_hash, token_prefix, client_name, client_email, client_phone, preferred_language, expires_at, now),
            )
            row = conn.execute("SELECT * FROM client_share_links WHERE id = ?", (lid,)).fetchone()
            return dict(row)

    def list_share_links_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM client_share_links WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_share_link_by_id(self, link_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM client_share_links WHERE id = ? AND user_id = ?",
                (link_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def get_share_link_by_token_hash(self, token_hash: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM client_share_links WHERE token_hash = ?",
                (token_hash,),
            ).fetchone()
            return dict(row) if row else None

    def update_share_link(self, link_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {"revoked_at", "last_accessed_at", "access_count"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return None
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [link_id]
        with self._lock, self._connect() as conn:
            cur = conn.execute(f"UPDATE client_share_links SET {set_clause} WHERE id = ?", values)
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM client_share_links WHERE id = ?", (link_id,)).fetchone()
            return dict(row) if row else None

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
        rid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO client_responses (
                    id, project_id, share_link_id, user_id, question_id, requirement_id,
                    client_name, response_text, response_language, additional_notes,
                    revalidation_summary, review_status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_OWNER_REVIEW', ?)
                """,
                (
                    rid, project_id, share_link_id, user_id, question_id, requirement_id,
                    client_name, response_text, response_language, additional_notes,
                    json.dumps(revalidation_summary or {}), now,
                ),
            )
            row = conn.execute("SELECT * FROM client_responses WHERE id = ?", (rid,)).fetchone()
            d = dict(row)
            d["revalidation_summary"] = _json_loads(d.get("revalidation_summary"), {})
            return d

    def list_client_responses_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM client_responses WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["revalidation_summary"] = _json_loads(d.get("revalidation_summary"), {})
                out.append(d)
            return out

    def update_client_response(
        self, response_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"review_status", "revalidation_summary"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if "revalidation_summary" in updates and not isinstance(updates["revalidation_summary"], str):
            updates["revalidation_summary"] = json.dumps(updates["revalidation_summary"])
        if not updates:
            return None
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [response_id, user_id]
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                f"UPDATE client_responses SET {set_clause} WHERE id = ? AND user_id = ?", values
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM client_responses WHERE id = ?", (response_id,)).fetchone()
            d = dict(row)
            d["revalidation_summary"] = _json_loads(d.get("revalidation_summary"), {})
            return d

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
        aid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO client_approvals (
                    id, project_id, share_link_id, user_id, artifact_type,
                    artifact_version_id, version_number, decision, client_name,
                    comment, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (aid, project_id, share_link_id, user_id, artifact_type, artifact_version_id, version_number, decision, client_name, comment, now),
            )
            row = conn.execute("SELECT * FROM client_approvals WHERE id = ?", (aid,)).fetchone()
            return dict(row)

    def list_client_approvals_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM client_approvals WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    # --- Requirement Versions, Reviewer Comments & Impact Records ---
    def create_requirement_version(
        self,
        project_id: str,
        user_id: str,
        trigger_event: str,
        requirements_snapshot: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        vid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(version_number), 0) AS max_v FROM requirement_versions WHERE project_id = ? AND user_id = ?",
                (project_id, user_id),
            ).fetchone()
            next_v = int(row["max_v"]) + 1
            conn.execute(
                """
                INSERT INTO requirement_versions (
                    id, project_id, user_id, version_number, trigger_event, requirements_snapshot, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (vid, project_id, user_id, next_v, trigger_event, json.dumps(requirements_snapshot), now),
            )
            created = conn.execute("SELECT * FROM requirement_versions WHERE id = ?", (vid,)).fetchone()
            d = dict(created)
            d["requirements_snapshot"] = _json_loads(d.get("requirements_snapshot"), [])
            return d

    def list_requirement_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM requirement_versions WHERE project_id = ? AND user_id = ? ORDER BY version_number DESC",
                (project_id, user_id),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["requirements_snapshot"] = _json_loads(d.get("requirements_snapshot"), [])
                out.append(d)
            return out

    def create_reviewer_comment(
        self,
        project_id: str,
        requirement_id: str,
        user_id: str,
        author_name: str,
        comment_text: str,
        source_quote: Optional[str] = None,
    ) -> Dict[str, Any]:
        cid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO reviewer_comments (
                    id, project_id, requirement_id, user_id, author_name,
                    comment_text, source_quote, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN', ?)
                """,
                (cid, project_id, requirement_id, user_id, author_name, comment_text, source_quote, now),
            )
            row = conn.execute("SELECT * FROM reviewer_comments WHERE id = ?", (cid,)).fetchone()
            return dict(row)

    def list_reviewer_comments_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM reviewer_comments WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_reviewer_comment(
        self, comment_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        allowed = {"status", "resolved_at"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return None
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [comment_id, user_id]
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                f"UPDATE reviewer_comments SET {set_clause} WHERE id = ? AND user_id = ?", values
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM reviewer_comments WHERE id = ?", (comment_id,)).fetchone()
            return dict(row) if row else None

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
        iid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO change_impact_records (
                    id, project_id, user_id, from_version, to_version,
                    baseline_request_text, updated_request_text, summary, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (iid, project_id, user_id, from_version, to_version, baseline_request_text, updated_request_text, json.dumps(summary), now),
            )
            row = conn.execute("SELECT * FROM change_impact_records WHERE id = ?", (iid,)).fetchone()
            d = dict(row)
            d["summary"] = _json_loads(d.get("summary"), {})
            return d

    def list_change_impact_records_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM change_impact_records WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["summary"] = _json_loads(d.get("summary"), {})
                out.append(d)
            return out

    # --- Notifications & Communication Logs ---
    def get_notification_preferences(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM notification_preferences WHERE project_id = ? AND user_id = ?",
                (project_id, user_id),
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            for b in ("email_enabled", "whatsapp_enabled", "whatsapp_consent"):
                d[b] = bool(d.get(b))
            return d

    def upsert_notification_preferences(
        self, project_id: str, user_id: str, fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        now = _utc_now()
        existing = self.get_notification_preferences(project_id, user_id)
        merged = {
            "client_email": fields.get("client_email", existing.get("client_email") if existing else None),
            "client_whatsapp": fields.get("client_whatsapp", existing.get("client_whatsapp") if existing else None),
            "email_enabled": bool(fields.get("email_enabled", existing.get("email_enabled") if existing else True)),
            "whatsapp_enabled": bool(fields.get("whatsapp_enabled", existing.get("whatsapp_enabled") if existing else False)),
            "whatsapp_consent": bool(fields.get("whatsapp_consent", existing.get("whatsapp_consent") if existing else False)),
            "reminder_hours": int(fields.get("reminder_hours", existing.get("reminder_hours") if existing else 24)),
            "last_reminded_at": fields.get("last_reminded_at", existing.get("last_reminded_at") if existing else None),
        }
        with self._lock, self._connect() as conn:
            if existing:
                conn.execute(
                    """
                    UPDATE notification_preferences
                    SET client_email = ?, client_whatsapp = ?, email_enabled = ?, whatsapp_enabled = ?,
                        whatsapp_consent = ?, reminder_hours = ?, last_reminded_at = ?, updated_at = ?
                    WHERE project_id = ? AND user_id = ?
                    """,
                    (
                        merged["client_email"], merged["client_whatsapp"],
                        1 if merged["email_enabled"] else 0,
                        1 if merged["whatsapp_enabled"] else 0,
                        1 if merged["whatsapp_consent"] else 0,
                        merged["reminder_hours"], merged["last_reminded_at"], now,
                        project_id, user_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO notification_preferences (
                        id, project_id, user_id, client_email, client_whatsapp,
                        email_enabled, whatsapp_enabled, whatsapp_consent,
                        reminder_hours, last_reminded_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()), project_id, user_id,
                        merged["client_email"], merged["client_whatsapp"],
                        1 if merged["email_enabled"] else 0,
                        1 if merged["whatsapp_enabled"] else 0,
                        1 if merged["whatsapp_consent"] else 0,
                        merged["reminder_hours"], merged["last_reminded_at"], now,
                    ),
                )
        return self.get_notification_preferences(project_id, user_id) or {}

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
        cid = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO communication_logs (
                    id, project_id, user_id, channel, event_type, recipient, subject,
                    message_body, portal_url, status, provider_message_id, dedup_key,
                    retry_count, error_message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid, project_id, user_id, channel, event_type, recipient, subject,
                    message_body, portal_url, status, provider_message_id, dedup_key,
                    retry_count, error_message, now,
                ),
            )
            row = conn.execute("SELECT * FROM communication_logs WHERE id = ?", (cid,)).fetchone()
            return dict(row)

    def list_communication_logs_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM communication_logs WHERE project_id = ? AND user_id = ? ORDER BY created_at DESC",
                (project_id, user_id),
            ).fetchall()
            return [dict(r) for r in rows]
