from __future__ import annotations

import sqlite3
from pathlib import Path
SCHEMA_VERSION = 1


def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def initialize(db_path: str | Path) -> None:
    with connect(db_path) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise RuntimeError(
                f"Database schema {version} is newer than supported {SCHEMA_VERSION}"
            )
        if version == 0:
            db.executescript(
                """
                CREATE TABLE providers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    role TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0, 1)),
                    eligibility_state TEXT NOT NULL DEFAULT 'UNVERIFIED',
                    quota_state TEXT NOT NULL DEFAULT 'UNKNOWN',
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'ACTIVE'
                        CHECK(status IN ('ACTIVE', 'PAUSED', 'ARCHIVED')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE tasks (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE RESTRICT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'BACKLOG'
                        CHECK(status IN ('BACKLOG', 'READY', 'IN_PROGRESS',
                                         'IN_REVIEW', 'BLOCKED', 'DONE', 'CANCELLED')),
                    priority TEXT NOT NULL DEFAULT 'MEDIUM'
                        CHECK(priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
                    assignee TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE handoffs (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE RESTRICT,
                    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE RESTRICT,
                    classification TEXT NOT NULL
                        CHECK(classification IN ('PUBLIC', 'INTERNAL', 'CONFIDENTIAL', 'SECRET')),
                    prompt_text TEXT NOT NULL,
                    prompt_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PREPARED'
                        CHECK(status IN ('PREPARED', 'RESPONSE_RECORDED', 'CANCELLED')),
                    external_approval INTEGER NOT NULL DEFAULT 0
                        CHECK(external_approval IN (0, 1)),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE artifacts (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE RESTRICT,
                    handoff_id TEXT REFERENCES handoffs(id) ON DELETE RESTRICT,
                    kind TEXT NOT NULL CHECK(kind IN ('RESPONSE', 'NOTE', 'REFERENCE')),
                    title TEXT NOT NULL DEFAULT '',
                    content TEXT NOT NULL,
                    content_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE reviews (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE RESTRICT,
                    artifact_id TEXT REFERENCES artifacts(id) ON DELETE RESTRICT,
                    reviewer TEXT NOT NULL,
                    decision TEXT NOT NULL
                        CHECK(decision IN ('PENDING', 'APPROVED', 'CHANGES_REQUESTED', 'REJECTED')),
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE approvals (
                    id TEXT PRIMARY KEY,
                    subject_type TEXT NOT NULL,
                    subject_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVED', 'REJECTED')),
                    reason TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE usage_entries (
                    id TEXT PRIMARY KEY,
                    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE RESTRICT,
                    metric TEXT NOT NULL,
                    quantity REAL NOT NULL CHECK(quantity >= 0),
                    unit TEXT NOT NULL,
                    period_label TEXT NOT NULL DEFAULT '',
                    recorded_by TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor TEXT NOT NULL,
                    action TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    details_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE INDEX idx_tasks_project_status ON tasks(project_id, status);
                CREATE INDEX idx_handoffs_task ON handoffs(task_id, created_at);
                CREATE INDEX idx_artifacts_task ON artifacts(task_id, created_at);
                CREATE INDEX idx_audit_created ON audit_log(created_at);

                PRAGMA user_version = 1;
                """
            )
            from .services import seed_providers
            seed_providers(db)
        foreign_key_errors = db.execute("PRAGMA foreign_key_check").fetchall()
        if foreign_key_errors:
            raise RuntimeError(f"SQLite foreign-key check failed: {foreign_key_errors}")
        check = db.execute("PRAGMA quick_check").fetchone()[0]
        if check != "ok":
            raise RuntimeError(f"SQLite integrity check failed: {check}")


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    """Context-managed connection helper for callers that need raw SQL."""
    return connect(db_path)
