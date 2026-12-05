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
                """
            )

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        d["completeness_breakdown"] = _json_loads(d.get("completeness_breakdown"), {})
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
        }
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return self.get_project_for_user(project_id, user_id)
        if "completeness_breakdown" in updates and not isinstance(
            updates["completeness_breakdown"], str
        ):
            updates["completeness_breakdown"] = json.dumps(updates["completeness_breakdown"])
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
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                        suggested_options, user_answer, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
