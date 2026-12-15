# -*- coding: utf-8 -*-
"""Transactional SQLite migrations used by future local-storage backends.

The current VEIO runtime still uses JSON stores. This module is a guarded
migration engine for a future SQLite adoption, not an active runtime database.
Migration callbacks are trusted application code and must not call commit(),
rollback(), or change the connection's transaction mode themselves.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Callable

from .secrets import scrub_text

_MAX_MIGRATIONS = 1_000
_MAX_MIGRATION_NAME = 200
_MAX_SQLITE_INTEGER = (1 << 63) - 1


@dataclass(frozen=True)
class Migration:
    """One ordered schema migration."""
    version: int
    name: str
    apply: Callable[[sqlite3.Connection], None]


class MigrationError(RuntimeError):
    pass


def _validate_migrations(migrations: object) -> list[Migration]:
    if not isinstance(migrations, (list, tuple)):
        raise MigrationError("migrations must be a list or tuple")
    if len(migrations) > _MAX_MIGRATIONS:
        raise MigrationError("migration count exceeds the supported limit")

    seen: set[int] = set()
    validated: list[Migration] = []
    for migration in migrations:
        if not isinstance(migration, Migration):
            raise MigrationError("each migration must be a Migration instance")
        if (
            isinstance(migration.version, bool)
            or not isinstance(migration.version, int)
            or migration.version <= 0
            or migration.version > _MAX_SQLITE_INTEGER
        ):
            raise MigrationError("migration version must be a positive integer")
        if (
            not isinstance(migration.name, str)
            or not migration.name.strip()
            or len(migration.name) > _MAX_MIGRATION_NAME
        ):
            raise MigrationError("migration name must be a non-empty bounded string")
        if not callable(migration.apply):
            raise MigrationError(f"migration v{migration.version} has no callable apply function")
        if migration.version in seen:
            raise MigrationError(f"duplicate migration version: {migration.version}")
        seen.add(migration.version)
        validated.append(migration)

    return sorted(validated, key=lambda item: item.version)


def _ensure_version_table(conn: sqlite3.Connection) -> None:
    if not isinstance(conn, sqlite3.Connection):
        raise MigrationError("connection must be sqlite3.Connection")
    caller_transaction = conn.in_transaction
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_version ("
        " version INTEGER NOT NULL, "
        " applied_at TEXT NOT NULL DEFAULT (datetime('now'))"
        ")"
    )
    column_rows = conn.execute("PRAGMA table_info(schema_version)").fetchall()
    column_types = {row[1]: str(row[2]).upper() for row in column_rows}
    if (
        column_types.get("version") != "INTEGER"
        or column_types.get("applied_at") != "TEXT"
    ):
        raise MigrationError("schema_version table has an incompatible schema")

    rows = conn.execute("SELECT version FROM schema_version").fetchall()
    if len(rows) > _MAX_MIGRATIONS + 1:
        raise MigrationError("schema_version history exceeds the supported limit")
    versions = []
    for row in rows:
        value = row[0]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise MigrationError("schema_version contains an invalid version value")
        versions.append(value)
    if len(versions) != len(set(versions)):
        raise MigrationError("schema_version contains duplicate version rows")
    if not versions:
        conn.execute("INSERT INTO schema_version (version) VALUES (0)")
        # current_version() may initialize a fresh table outside the migration
        # engine. Do not leave an implicit transaction open in that case.
        if not caller_transaction and conn.in_transaction:
            conn.commit()
    elif min(versions) != 0 or len(versions) != max(versions) + 1:
        raise MigrationError("schema_version history is not contiguous")


def current_version(conn: sqlite3.Connection) -> int:
    _ensure_version_table(conn)
    value = conn.execute(
        "SELECT COALESCE(MAX(version), 0) FROM schema_version"
    ).fetchone()[0]
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise MigrationError("database current version is invalid")
    return value


def apply_migrations(conn: sqlite3.Connection, migrations: list) -> int:
    """Apply newer migrations in order, each in an isolated explicit transaction.

    Existing caller transactions are rejected instead of being committed or
    rolled back implicitly. The caller's isolation_level is restored afterward.
    """
    if not isinstance(conn, sqlite3.Connection):
        raise MigrationError("connection must be sqlite3.Connection")
    if conn.in_transaction:
        raise MigrationError("connection already has an active transaction")

    ordered = _validate_migrations(migrations)
    original_isolation_level = conn.isolation_level
    applied = 0
    try:
        conn.isolation_level = None
        _ensure_version_table(conn)
        for migration in ordered:
            version = current_version(conn)
            if migration.version <= version:
                continue
            if migration.version != version + 1:
                raise MigrationError(
                    f"gap: current v{version}, migration v{migration.version} skips a version"
                )

            try:
                conn.execute("BEGIN")
                migration.apply(conn)
                if not conn.in_transaction:
                    raise MigrationError(
                        f"migration v{migration.version} ended its own transaction"
                    )
                conn.execute(
                    "INSERT INTO schema_version (version) VALUES (?)",
                    (migration.version,),
                )
                conn.commit()
            except Exception as exc:
                if conn.in_transaction:
                    conn.rollback()
                safe_error = scrub_text(str(exc), max_chars=500)
                raise MigrationError(
                    f"v{migration.version} ({scrub_text(migration.name, max_chars=100)}) failed: {safe_error}"
                ) from None
            applied += 1
        return applied
    finally:
        if conn.in_transaction:
            conn.rollback()
        conn.isolation_level = original_isolation_level
