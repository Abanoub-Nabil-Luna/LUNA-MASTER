"""Catalog feature: LOKY-047 (الأرشيف الذكي).

A local archive ledger with optional SQLite persistence, SHA-256 deduplication,
tags, allow-listed roots, an append-only audit trail, metadata-only retention, and
optional extracted-text search protected before persistent storage on Windows.

The module never moves or deletes source files. Expiry and purge operate on index
records only; deleting a user's original file is deliberately outside this API.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from modules.foundation.local_protection import LocalProtectionUnavailable, WindowsDpapiProtector

FEATURE_ID = "LOKY-047"
FEATURE_NAME = "الأرشيف الذكي"
CHUNK = 1 << 20
MAX_CONTENT_CHARS = 120_000
MAX_MEMORY_SEARCH_CHARS = 10_000_000
_MAX_TAGS = 64
_MAX_TAG_CHARS = 128
_MAX_RETENTION_DAYS = 36500
_CONTENT_PROTECTED_PREFIX = "veio-protected-v1:"
_CONTENT_MIGRATION_KEY = "content_protection_migration_pending"
_UNSET = object()


def _utc_now(value: datetime | None = None) -> datetime:
    if value is None:
        value = datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _iso(value: datetime | None = None) -> str:
    return _utc_now(value).isoformat(timespec="microseconds")


def _expires_at(indexed_at: str, retention_days: int | None) -> str | None:
    if retention_days is None:
        return None
    base = datetime.fromisoformat(indexed_at)
    return _iso(base + timedelta(days=retention_days))


def _normalise_tags(tags) -> list[str]:
    if tags is None:
        return []
    if isinstance(tags, str):
        tags = [tags]
    result = []
    for value in tags:
        if not isinstance(value, str):
            raise ValueError("Archive tags must be strings.")
        tag = value.strip()
        if not tag:
            continue
        if len(tag) > _MAX_TAG_CHARS:
            raise ValueError("Archive tags must not exceed 128 characters.")
        result.append(tag)
    return sorted(set(result), key=str.casefold)[:_MAX_TAGS]


def hash_file(path, chunk_size: int = CHUNK) -> str:
    """Return a SHA-256 digest using bounded reads."""
    if isinstance(chunk_size, bool) or not isinstance(chunk_size, int) or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(int(chunk_size))
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


class ArchiveIndex:
    """Persistent (or in-memory) archive metadata ledger.

    database_path: SQLite file path. None preserves legacy in-memory behavior.
    allowed_roots: Optional roots; resolved files must remain inside one of them.
    retention_days: Optional default retention period for index records.
    content_protector: Optional protect(bytes)/unprotect(bytes) provider for durable
        extracted text. On Windows, persistent databases default to current-user DPAPI.

    A purge removes only index rows. Original files are never unlinked.
    """

    def __init__(self, database_path=None, *, allowed_roots=(), retention_days=_UNSET, content_protector=None):
        self.retention_days = None
        self._lock = threading.RLock()
        self._allowed_roots = tuple(
            Path(root).expanduser().resolve(strict=False) for root in (allowed_roots or ())
        )

        if database_path is None:
            self._database_path = ":memory:"
        else:
            database = Path(database_path).expanduser()
            database.parent.mkdir(parents=True, exist_ok=True)
            self._database_path = str(database)

        self._connection = sqlite3.connect(
            self._database_path, timeout=10, check_same_thread=False
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA busy_timeout = 10000")
        self._connection.execute("PRAGMA secure_delete = ON")
        if self._database_path != ":memory:":
            self._connection.execute("PRAGMA journal_mode = WAL")
        self._create_schema()
        saved_policy = self._connection.execute(
            "SELECT value FROM archive_settings WHERE key = 'retention_days'"
        ).fetchone()
        if retention_days is _UNSET:
            if saved_policy is not None:
                try:
                    stored_policy = json.loads(saved_policy["value"])
                    self._validate_retention(stored_policy)
                except (TypeError, ValueError):
                    self._connection.close()
                    raise ValueError("Stored archive retention policy is invalid.") from None
                self.retention_days = stored_policy
        else:
            self._validate_retention(retention_days)
            self.set_retention_policy(retention_days)

        if content_protector is False:
            content_protector = None
        elif content_protector is None and self._database_path != ":memory:" and os.name == "nt":
            try:
                content_protector = WindowsDpapiProtector()
            except LocalProtectionUnavailable:
                content_protector = None
        if content_protector is not None and not all(
            callable(getattr(content_protector, method, None)) for method in ("protect", "unprotect")
        ):
            self._connection.close()
            raise TypeError("content_protector must provide protect(bytes) and unprotect(bytes).")
        self._content_protector = content_protector
        self._content_protection_ready = self._database_path == ":memory:"
        self._content_protection_error = ""
        if self._database_path != ":memory:":
            if self._content_protector is None:
                self._content_protection_error = "protector_unavailable"
            elif self._probe_content_protector():
                self._content_protection_ready = True
                self._migrate_legacy_content()

        # FTS indexes decrypted text only in this process's private memory.
        # The persistent SQLite database continues to store DPAPI ciphertext.
        self._memory_search_connection = None
        self._memory_content_paths: set[str] = set()
        self._memory_content_chars: dict[str, int] = {}
        self._memory_search_lengths: dict[str, int] = {}
        self._memory_search_chars = 0
        self._memory_search_disabled_due_to_size = False
        self._initialize_memory_content_search()

    def _probe_content_protector(self) -> bool:
        """Confirm both encryption and decryption work before exposing content search."""
        probe = secrets.token_bytes(32)
        try:
            encrypted = self._content_protector.protect(probe)
            if not isinstance(encrypted, (bytes, bytearray)):
                raise TypeError("Content protector must return bytes.")
            restored = self._content_protector.unprotect(bytes(encrypted))
            if not isinstance(restored, bytes) or not secrets.compare_digest(restored, probe):
                raise LocalProtectionUnavailable("Local content protection round-trip failed.")
            return True
        except Exception as exc:
            self._content_protection_error = type(exc).__name__
            return False

    @property
    def content_protection_available(self) -> bool:
        """Whether this database can safely persist and search extracted text."""
        return bool(self._content_protection_ready)

    @property
    def content_protection_error(self) -> str:
        """Non-sensitive reason why durable content indexing is unavailable."""
        return self._content_protection_error


    @property
    def has_unprotected_persistent_content(self) -> bool:
        """Detect legacy plaintext rows or an unfinished SQLite compaction marker.

        This only reads metadata/prefixes; it never returns legacy plaintext.
        """
        if self._database_path == ":memory:":
            return False
        with self._lock:
            row = self._connection.execute(
                """
                SELECT 1 FROM archive_content
                WHERE content_protection_version != 1
                   OR substr(content_text, 1, ?) != ?
                   OR substr(content_search, 1, ?) != ?
                LIMIT 1
                """,
                (
                    len(_CONTENT_PROTECTED_PREFIX), _CONTENT_PROTECTED_PREFIX,
                    len(_CONTENT_PROTECTED_PREFIX), _CONTENT_PROTECTED_PREFIX,
                ),
            ).fetchone()
            if row is not None:
                return True
            pending = self._connection.execute(
                "SELECT 1 FROM archive_settings WHERE key = ?",
                (_CONTENT_MIGRATION_KEY,),
            ).fetchone()
            return pending is not None

    def _encode_content(self, value: str) -> str:
        if self._database_path == ":memory:":
            return value
        if self._content_protector is None or not self._content_protection_ready:
            raise LocalProtectionUnavailable("Encrypted persistent archive content is unavailable.")
        protected = self._content_protector.protect(value.encode("utf-8"))
        if not isinstance(protected, (bytes, bytearray)):
            raise TypeError("Content protector must return bytes.")
        encoded = base64.b64encode(bytes(protected)).decode("ascii")
        return _CONTENT_PROTECTED_PREFIX + encoded

    def _decode_content(
        self,
        value,
        protection_version: int = 0,
        *,
        allow_legacy: bool = False,
    ) -> str | None:
        """Decode one row using its schema-level protection version.

        Version 0 is legacy plaintext and is never exposed from a persistent DB
        except during an explicit migration/import. Version 1 is protected data.
        Unknown versions fail closed.
        """
        if not isinstance(value, str):
            return None
        try:
            version = int(protection_version)
        except (TypeError, ValueError):
            return None
        if version == 0:
            if self._database_path == ":memory:" or allow_legacy:
                return value
            return None
        if version != 1 or not value.startswith(_CONTENT_PROTECTED_PREFIX):
            return None
        if self._database_path != ":memory:" and not self._content_protection_ready:
            return None
        if self._content_protector is None:
            return None
        try:
            payload = base64.b64decode(
                value[len(_CONTENT_PROTECTED_PREFIX):].encode("ascii"),
                validate=True,
            )
            plaintext = self._content_protector.unprotect(payload)
            return plaintext.decode("utf-8")
        except (ValueError, TypeError, UnicodeDecodeError, OSError, RuntimeError):
            return None

    def _migrate_legacy_content(self) -> None:
        """Encrypt legacy plaintext content and compact SQLite before enabling search.

        A durable pending marker makes interrupted compaction retry on the next
        startup. If compaction cannot complete (for example, another process has
        the database open), content search remains disabled rather than silently
        claiming the legacy plaintext has been removed from SQLite/WAL pages.
        """
        if self._database_path == ":memory:" or self._content_protector is None:
            return
        try:
            with self._lock:
                rows = self._connection.execute(
                    """
                    SELECT path, content_text, content_search, content_protection_version
                    FROM archive_content
                    """
                ).fetchall()
                pending = self._connection.execute(
                    "SELECT 1 FROM archive_settings WHERE key = ?",
                    (_CONTENT_MIGRATION_KEY,),
                ).fetchone()
                legacy_rows = [
                    row for row in rows
                    if int(row["content_protection_version"] or 0) == 0
                ]
                unknown_rows = [
                    row for row in rows
                    if int(row["content_protection_version"] or 0) not in (0, 1)
                ]
                corrupt_protected_rows = [
                    row for row in rows
                    if int(row["content_protection_version"] or 0) == 1
                    and (
                        not str(row["content_text"]).startswith(_CONTENT_PROTECTED_PREFIX)
                        or not str(row["content_search"]).startswith(_CONTENT_PROTECTED_PREFIX)
                    )
                ]
                if unknown_rows:
                    raise RuntimeError("Archive content uses an unsupported protection version.")
                if corrupt_protected_rows:
                    raise RuntimeError("Protected archive content has an invalid envelope.")
                if not legacy_rows and pending is None:
                    return

                with self._connection:
                    self._connection.execute(
                        """
                        INSERT INTO archive_settings(key, value) VALUES (?, ?)
                        ON CONFLICT(key) DO UPDATE SET value = excluded.value
                        """,
                        (_CONTENT_MIGRATION_KEY, _iso()),
                    )
                    for row in legacy_rows:
                        text_value = str(row["content_text"])
                        search_value = str(row["content_search"])
                        # Version 0 is legacy plaintext even if the document's
                        # literal text happens to begin with our envelope prefix.
                        protected_text = self._encode_content(text_value)
                        protected_search = self._encode_content(search_value)
                        self._connection.execute(
                            """
                            UPDATE archive_content
                            SET content_text = ?, content_search = ?,
                                content_protection_version = 1
                            WHERE path = ?
                            """,
                            (protected_text, protected_search, str(row["path"])),
                        )
                    if legacy_rows:
                        self._event(
                            "legacy_archive_content_encrypted",
                            None,
                            {"records": len(legacy_rows), "protection": "local_protector"},
                            _iso(),
                        )

                self._connection.commit()
                checkpoint = self._connection.execute(
                    "PRAGMA wal_checkpoint(TRUNCATE)"
                ).fetchone()
                if checkpoint is not None and int(checkpoint[0]) != 0:
                    raise RuntimeError("SQLite WAL checkpoint is busy.")
                self._connection.execute("VACUUM")
                with self._connection:
                    self._connection.execute(
                        "DELETE FROM archive_settings WHERE key = ?",
                        (_CONTENT_MIGRATION_KEY,),
                    )
            self._content_protection_ready = True
        except Exception as exc:
            self._content_protection_ready = False
            self._content_protection_error = type(exc).__name__

    @staticmethod
    def _validate_retention(days):
        if days is None:
            return
        if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= _MAX_RETENTION_DAYS:
            raise ValueError(f"retention_days must be between 1 and {_MAX_RETENTION_DAYS}, or None.")

    def _create_schema(self):
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS archive_items (
                path TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                size INTEGER NOT NULL CHECK(size >= 0),
                sha256 TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                indexed_at TEXT NOT NULL,
                modified_at TEXT NOT NULL,
                expires_at TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_archive_items_sha256
                ON archive_items(sha256);
            CREATE INDEX IF NOT EXISTS idx_archive_items_expires
                ON archive_items(expires_at);
            CREATE TABLE IF NOT EXISTS archive_content (
                path TEXT PRIMARY KEY,
                content_text TEXT NOT NULL,
                content_search TEXT NOT NULL,
                content_sha256 TEXT NOT NULL,
                extracted_at TEXT NOT NULL,
                content_protection_version INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(path) REFERENCES archive_items(path) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_archive_content_hash
                ON archive_content(content_sha256);
            CREATE TABLE IF NOT EXISTS archive_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS archive_events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                path TEXT,
                details_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_archive_events_created
                ON archive_events(created_at);
            CREATE TRIGGER IF NOT EXISTS archive_events_no_update
            BEFORE UPDATE ON archive_events
            BEGIN
                SELECT RAISE(ABORT, 'archive event ledger is append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS archive_events_no_delete
            BEFORE DELETE ON archive_events
            BEGIN
                SELECT RAISE(ABORT, 'archive event ledger is append-only');
            END;
            CREATE TABLE IF NOT EXISTS archive_retention_decisions (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL,
                decision TEXT NOT NULL,
                note TEXT,
                decided_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_retention_decisions_path
                ON archive_retention_decisions(path);
            CREATE TRIGGER IF NOT EXISTS retention_decisions_no_update
            BEFORE UPDATE ON archive_retention_decisions
            BEGIN
                SELECT RAISE(ABORT, 'retention decisions are append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS retention_decisions_no_delete
            BEFORE DELETE ON archive_retention_decisions
            BEGIN
                SELECT RAISE(ABORT, 'retention decisions are append-only');
            END;
            """
        )

        # Additive migration for SQLite databases created before row-level
        # protection metadata existed. Existing rows are explicitly legacy v0.
        content_columns = {
            row[1] for row in self._connection.execute(
                "PRAGMA table_info(archive_content)"
            ).fetchall()
        }
        if "content_protection_version" not in content_columns:
            self._connection.execute(
                "ALTER TABLE archive_content ADD COLUMN "
                "content_protection_version INTEGER NOT NULL DEFAULT 0"
            )
            self._connection.commit()

    def _initialize_memory_content_search(self) -> None:
        """Build an ephemeral trigram FTS5 index from decryptable content.

        No plaintext FTS table or search column is written to the persistent
        archive database. The fallback path decrypts rows only while searching.
        """
        with self._lock:
            self._memory_content_paths.clear()
            self._memory_content_chars.clear()
            self._memory_search_lengths.clear()
            self._memory_search_chars = 0
            rows = self._connection.execute(
                """
                SELECT path, content_text, content_search, content_protection_version
                FROM archive_content
                """
            ).fetchall()
            search_rows = []
            for row in rows:
                path = str(row["path"])
                self._memory_content_paths.add(path)
                text_value = self._decode_content(
                    row["content_text"], row["content_protection_version"]
                )
                search_value = self._decode_content(
                    row["content_search"], row["content_protection_version"]
                )
                if text_value is not None and search_value is not None:
                    self._memory_content_chars[path] = len(text_value)
                    self._memory_search_lengths[path] = len(search_value)
                    self._memory_search_chars += len(search_value)
                    search_rows.append((path, search_value))

            if self._memory_search_chars > MAX_MEMORY_SEARCH_CHARS:
                self._memory_search_disabled_due_to_size = True
                return
            try:
                memory = sqlite3.connect(":memory:", check_same_thread=False)
                memory.execute("PRAGMA temp_store = MEMORY")
                memory.execute(
                    """
                    CREATE VIRTUAL TABLE archive_content_fts
                    USING fts5(path UNINDEXED, content_search, tokenize='trigram')
                    """
                )
                for path, search_value in search_rows:
                    memory.execute(
                        "INSERT INTO archive_content_fts(path, content_search) VALUES (?, ?)",
                        (path, search_value),
                    )
                memory.commit()
                self._memory_search_connection = memory
            except sqlite3.OperationalError:
                try:
                    memory.close()
                except (UnboundLocalError, sqlite3.Error):
                    pass
                self._memory_search_connection = None

    def _cache_memory_content(self, path: str, text_value: str, search_value: str) -> None:
        """Update only the in-memory content index after a durable write succeeds."""
        key = str(path)
        with self._lock:
            self._memory_content_paths.add(key)
            self._memory_content_chars[key] = len(text_value)
            previous_search_length = self._memory_search_lengths.get(key, 0)
            new_search_length = len(search_value)
            self._memory_search_chars = max(
                0, self._memory_search_chars - previous_search_length
            ) + new_search_length
            self._memory_search_lengths[key] = new_search_length
            if self._memory_search_chars > MAX_MEMORY_SEARCH_CHARS:
                self._memory_search_disabled_due_to_size = True
                if self._memory_search_connection is not None:
                    self._memory_search_connection.close()
                    self._memory_search_connection = None
            if self._memory_search_connection is not None and not self._memory_search_disabled_due_to_size:
                try:
                    with self._memory_search_connection:
                        self._memory_search_connection.execute(
                            "DELETE FROM archive_content_fts WHERE path = ?", (key,)
                        )
                        self._memory_search_connection.execute(
                            "INSERT INTO archive_content_fts(path, content_search) VALUES (?, ?)",
                            (key, search_value),
                        )
                except sqlite3.Error:
                    self._memory_search_connection.close()
                    self._memory_search_connection = None

    def _drop_memory_content(self, path: str) -> None:
        key = str(path)
        with self._lock:
            self._memory_content_paths.discard(key)
            self._memory_content_chars.pop(key, None)
            self._memory_search_chars = max(
                0, self._memory_search_chars - self._memory_search_lengths.pop(key, 0)
            )
            if self._memory_search_connection is not None:
                try:
                    with self._memory_search_connection:
                        self._memory_search_connection.execute(
                            "DELETE FROM archive_content_fts WHERE path = ?", (key,)
                        )
                except sqlite3.Error:
                    self._memory_search_connection.close()
                    self._memory_search_connection = None

    def _search_memory_content(self, needle: str) -> set[str]:
        if not needle:
            return set()
        with self._lock:
            if self._memory_search_connection is not None and len(needle) >= 3:
                try:
                    phrase = '"' + needle.replace('"', '""') + '"'
                    rows = self._memory_search_connection.execute(
                        "SELECT path FROM archive_content_fts WHERE content_search MATCH ?",
                        (phrase,),
                    ).fetchall()
                    return {str(row[0]) for row in rows}
                except sqlite3.OperationalError:
                    # Fall back to literal substring search for unusual FTS syntax.
                    pass

            matches: set[str] = set()
            rows = self._connection.execute(
                """
                SELECT path, content_search, content_protection_version
                FROM archive_content
                """
            ).fetchall()
            for row in rows:
                search_value = self._decode_content(
                    row["content_search"], row["content_protection_version"]
                )
                if search_value is not None and needle in search_value:
                    matches.add(str(row["path"]))
            return matches

    def _path_for_index(self, path):
        try:
            raw = Path(path).expanduser()
            if raw.is_symlink():
                return None, "error_symbolic_link"
            resolved = raw.resolve(strict=True)
        except (OSError, RuntimeError, TypeError, ValueError):
            return None, "error_file_not_found"
        if not resolved.is_file():
            return None, "error_file_not_found"
        if self._allowed_roots and not self._is_allowed(resolved):
            return None, "error_path_outside_allowed_roots"
        return resolved, None

    def _path_for_record(self, path):
        try:
            raw = Path(path).expanduser()
            resolved = raw.resolve(strict=False)
        except (OSError, RuntimeError, TypeError, ValueError):
            return None
        if self._allowed_roots and not self._is_allowed(resolved):
            return None
        return resolved

    def _is_allowed(self, path: Path) -> bool:
        for root in self._allowed_roots:
            try:
                path.relative_to(root)
                return True
            except ValueError:
                continue
        return False

    @staticmethod
    def _record(row) -> dict:
        return {
            "path": row["path"],
            "name": row["name"],
            "size": int(row["size"]),
            "sha256": row["sha256"],
            "tags": json.loads(row["tags_json"]),
            "indexed_at": row["indexed_at"],
            "modified_at": row["modified_at"],
            "expires_at": row["expires_at"],
        }

    def _event(self, event_type: str, path: str | None, details: dict, now: str):
        self._connection.execute(
            """
            INSERT INTO archive_events(event_type, path, details_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (event_type, path, json.dumps(details, ensure_ascii=False, sort_keys=True), now),
        )

    def index_file(self, path, *, sha256=None, tags=None) -> dict:
        resolved, error = self._path_for_index(path)
        if error:
            return {"status": error, "path": str(path)}

        try:
            before = resolved.stat()
            digest = hash_file(resolved)
            after = resolved.stat()
        except OSError:
            return {"status": "error_file_unreadable", "path": str(resolved)}

        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            return {"status": "error_file_changed_during_index", "path": str(resolved)}
        if sha256 is not None:
            if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
                return {"status": "error_invalid_sha256", "path": str(resolved)}
            if digest != sha256.lower():
                return {"status": "error_sha256_mismatch", "path": str(resolved)}

        try:
            clean_tags = _normalise_tags(tags) if tags is not None else None
        except (TypeError, ValueError):
            return {"status": "error_invalid_tags", "path": str(resolved)}

        key = str(resolved)
        now = _iso()
        modified_at = _iso(datetime.fromtimestamp(after.st_mtime, timezone.utc))
        content_invalidated = False
        with self._lock, self._connection:
            existing = self._connection.execute(
                "SELECT indexed_at, tags_json, sha256 FROM archive_items WHERE path = ?", (key,)
            ).fetchone()
            indexed_at = existing["indexed_at"] if existing else now
            if existing is not None and existing["sha256"] != digest:
                # The extracted text belongs to the previous source revision.
                # Remove it rather than returning stale search results.
                removed_content = self._connection.execute(
                    "DELETE FROM archive_content WHERE path = ?", (key,)
                ).rowcount
                if removed_content:
                    content_invalidated = True
                    self._event(
                        "content_invalidated",
                        key,
                        {"previous_file_sha256": existing["sha256"], "current_file_sha256": digest},
                        now,
                    )
            stored_tags = (
                json.dumps(clean_tags, ensure_ascii=False)
                if clean_tags is not None
                else (existing["tags_json"] if existing else "[]")
            )
            expiry = _expires_at(indexed_at, self.retention_days)
            self._connection.execute(
                """
                INSERT INTO archive_items
                    (path, name, size, sha256, tags_json, indexed_at, modified_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    name=excluded.name, size=excluded.size, sha256=excluded.sha256,
                    tags_json=excluded.tags_json, modified_at=excluded.modified_at,
                    expires_at=excluded.expires_at
                """,
                (key, resolved.name, int(after.st_size), digest, stored_tags,
                 indexed_at, modified_at, expiry),
            )
            self._event(
                "item_indexed" if existing is None else "item_refreshed",
                key,
                {"name": resolved.name, "size": int(after.st_size), "sha256": digest},
                now,
            )
        if content_invalidated:
            self._drop_memory_content(key)
        return {"status": "ok", "path": key, "sha256": digest, "expires_at": expiry}

    def index_content(self, path, content: str) -> dict:
        """Persist user-approved extracted text locally for full-text substring search.

        This stores extracted text (not the source file bytes) in the local SQLite
        database. Callers must make the user opt in before invoking this method.
        """
        resolved = self._path_for_record(path)
        if resolved is None:
            return {"status": "error_invalid_path", "path": str(path)}
        if not isinstance(content, str):
            return {"status": "error_invalid_content", "path": str(resolved)}
        clean = content.strip()
        if not clean:
            return {"status": "error_empty_content", "path": str(resolved)}
        if len(clean) > MAX_CONTENT_CHARS:
            return {
                "status": "error_content_too_large",
                "path": str(resolved),
                "max_chars": MAX_CONTENT_CHARS,
                "actual_chars": len(clean),
            }
        if not self._content_protection_ready:
            return {"status": "error_content_protection_unavailable", "path": str(resolved)}

        try:
            stored_text = self._encode_content(clean)
            stored_search = self._encode_content(clean.casefold())
        except Exception as exc:
            return {
                "status": "error_content_protection_failed",
                "path": str(resolved),
                "reason": type(exc).__name__,
            }

        key = str(resolved)
        digest = hashlib.sha256(clean.encode("utf-8")).hexdigest()
        now = _iso()
        if not resolved.is_file():
            return {"status": "error_file_not_found", "path": key}
        try:
            before = resolved.stat()
            current_file_sha256 = hash_file(resolved)
            after = resolved.stat()
        except OSError:
            return {"status": "error_file_unreadable", "path": key}
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            return {"status": "error_source_changed_during_content_index", "path": key}

        with self._lock, self._connection:
            source = self._connection.execute(
                "SELECT sha256 FROM archive_items WHERE path = ?", (key,)
            ).fetchone()
            if source is None:
                return {"status": "error_archive_record_missing", "path": key}
            if current_file_sha256 != source["sha256"]:
                return {"status": "error_source_changed_since_archive", "path": key}
            previous = self._connection.execute(
                "SELECT 1 FROM archive_content WHERE path = ?", (key,)
            ).fetchone()
            self._connection.execute(
                """
                INSERT INTO archive_content
                    (path, content_text, content_search, content_sha256, extracted_at,
                     content_protection_version)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    content_text=excluded.content_text,
                    content_search=excluded.content_search,
                    content_sha256=excluded.content_sha256,
                    extracted_at=excluded.extracted_at,
                    content_protection_version=excluded.content_protection_version
                """,
                (
                    key, stored_text, stored_search, digest, now,
                    0 if self._database_path == ":memory:" else 1,
                ),
            )
            self._event(
                "content_indexed" if previous is None else "content_refreshed",
                key,
                {"content_sha256": digest, "content_chars": len(clean)},
                now,
            )
        self._cache_memory_content(key, clean, clean.casefold())
        return {
            "status": "ok",
            "path": key,
            "content_sha256": digest,
            "content_chars": len(clean),
        }

    def get_indexed_content(self, path) -> str | None:
        resolved = self._path_for_record(path)
        if resolved is None:
            return None
        with self._lock:
            row = self._connection.execute(
                "SELECT content_text, content_protection_version FROM archive_content WHERE path = ?",
                (str(resolved),),
            ).fetchone()
        return self._decode_content(
            row["content_text"], row["content_protection_version"]
        ) if row else None

    def get_item(self, path) -> dict | None:
        resolved = self._path_for_record(path)
        if resolved is None:
            return None
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM archive_items WHERE path = ?", (str(resolved),)
            ).fetchone()
        return self._record(row) if row else None

    def list_items(self, *, query=None, tag=None, include_expired=True, now=None) -> list[dict]:
        needle = str(query).casefold().strip() if query else None
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM archive_items ORDER BY path COLLATE NOCASE"
            ).fetchall()
            content_paths = set(self._memory_content_paths)
            content_meta = dict(self._memory_content_chars)
        content_matches = self._search_memory_content(needle) if needle else set()
        now_text = _iso(now)
        wanted_tag = str(tag).strip() if tag is not None else None
        result = []
        for row in rows:
            item = self._record(row)
            indexed_chars = content_meta.get(item["path"], 0)
            item["content_indexed"] = item["path"] in content_paths
            item["content_chars"] = indexed_chars
            if not include_expired and item["expires_at"] and item["expires_at"] <= now_text:
                continue
            if wanted_tag is not None and wanted_tag not in item["tags"]:
                continue
            if needle and needle not in item["name"].casefold() and needle not in item["path"].casefold() and item["path"] not in content_matches:
                continue
            result.append(item)
        return result

    def find_by_tag(self, tag) -> list:
        return self.list_items(tag=str(tag))

    def find_duplicates(self) -> list:
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM archive_items ORDER BY path COLLATE NOCASE"
            ).fetchall()
        by_hash = {}
        for row in rows:
            item = self._record(row)
            by_hash.setdefault(item["sha256"], []).append(item)
        return sorted(
            (group for group in by_hash.values() if len(group) > 1),
            key=lambda group: group[0]["path"].casefold(),
        )

    def update_tags(self, path, tags) -> bool:
        resolved = self._path_for_record(path)
        if resolved is None:
            return False
        try:
            clean_tags = _normalise_tags(tags)
        except (TypeError, ValueError):
            return False
        key = str(resolved)
        now = _iso()
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT 1 FROM archive_items WHERE path = ?", (key,)
            ).fetchone()
            if row is None:
                return False
            self._connection.execute(
                "UPDATE archive_items SET tags_json = ? WHERE path = ?",
                (json.dumps(clean_tags, ensure_ascii=False), key),
            )
            self._event("item_tags_updated", key, {"tags": clean_tags}, now)
        return True

    RETENTION_DECISIONS = ("keep", "archive", "delete_approved", "dismiss")

    def retention_candidates(self, *, older_than_days: float, tags=None) -> list[dict]:
        """ترشيح إبلاغي فقط — لا حذف هنا أبدًا (مراجعة بشرية قبل أي قرار)."""
        if older_than_days <= 0:
            return []
        cutoff = _iso(datetime.now(timezone.utc) - timedelta(days=float(older_than_days)))
        wanted = {str(t) for t in (tags or [])}
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM archive_items WHERE indexed_at <= ? "
                "ORDER BY indexed_at, path COLLATE NOCASE",
                (cutoff,),
            ).fetchall()
        out = []
        for row in rows:
            item = self._record(row)
            if wanted and not (wanted & set(item["tags"])):
                continue
            out.append(item)
        return out

    def record_retention_decision(self, path, decision, *, note: str | None = None) -> dict:
        """توثيق قرار مراجعة لمرشح احتفاظ — قرار لا تنفيذ.

        «delete_approved» تسجيل موافقة المستخدم فقط؛ الحذف الفعلي يبقى في مساره
        الخاص ببوابة الصلاحيات المركزية ولا يجري هنا إطلاقًا. كل قرار يُحفظ في
        سجل ملحق-فقط بتاريخه، والقرارات القديمة تبقى ظاهرة بلا مسح.
        """
        decision = str(decision or "").strip()
        if decision not in self.RETENTION_DECISIONS:
            return {"status": "error_invalid_decision",
                    "allowed": list(self.RETENTION_DECISIONS)}
        resolved = self._path_for_record(path)
        if resolved is None:
            return {"status": "error_not_indexed", "path": str(path)}
        key = str(resolved)
        now = _iso()
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT 1 FROM archive_items WHERE path = ?", (key,)
            ).fetchone()
            if row is None:
                return {"status": "error_not_indexed", "path": key}
            clean_note = str(note)[:300] if note else None
            self._connection.execute(
                """
                INSERT INTO archive_retention_decisions(path, decision, note, decided_at)
                VALUES (?, ?, ?, ?)
                """,
                (key, decision, clean_note, now),
            )
            self._event(
                "retention_decision_recorded", key,
                {"decision": decision, "note": clean_note}, now,
            )
        return {"status": "ok", "path": key, "decision": decision, "persisted": True}

    def pending_retention_candidates(self, *, older_than_days: float, tags=None) -> list[dict]:
        """المرشحون الذين لم يصدر بشأنهم قرار مراجعة بعد — للواجهة والمراجعة."""
        with self._lock:
            decided = {
                row["path"] for row in self._connection.execute(
                    "SELECT DISTINCT path FROM archive_retention_decisions"
                ).fetchall()
            }
        return [c for c in self.retention_candidates(older_than_days=older_than_days, tags=tags)
                if c["path"] not in decided]

    def retention_history(self, path) -> list[dict]:
        resolved = self._path_for_record(path)
        if resolved is None:
            return []
        with self._lock:
            rows = self._connection.execute(
                "SELECT decision, note, decided_at FROM archive_retention_decisions "
                "WHERE path = ? ORDER BY seq",
                (str(resolved),),
            ).fetchall()
        return [{"decision": r["decision"], "note": r["note"],
                 "decided_at": r["decided_at"]} for r in rows]

    def set_retention_policy(self, days: int | None) -> int:
        self._validate_retention(days)
        now = _iso()
        with self._lock, self._connection:
            rows = self._connection.execute(
                "SELECT path, indexed_at FROM archive_items"
            ).fetchall()
            for row in rows:
                expiry = _expires_at(row["indexed_at"], days)
                self._connection.execute(
                    "UPDATE archive_items SET expires_at = ? WHERE path = ?",
                    (expiry, row["path"]),
                )
            self.retention_days = days
            self._connection.execute(
                """
                INSERT INTO archive_settings(key, value) VALUES ('retention_days', ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (json.dumps(days),),
            )
            self._event(
                "retention_policy_changed", None,
                {"retention_days": days, "updated_items": len(rows)}, now,
            )
        return len(rows)

    def expired_items(self, now=None) -> list[dict]:
        now_text = _iso(now)
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT * FROM archive_items
                WHERE expires_at IS NOT NULL AND expires_at <= ?
                ORDER BY expires_at, path
                """,
                (now_text,),
            ).fetchall()
        return [self._record(row) for row in rows]

    def purge_expired(self, now=None, *, dry_run=True) -> dict:
        """Remove expired index rows only; source files are never deleted."""
        timestamp = _iso(now)
        with self._lock:
            # Acquire SQLite's write reservation before selecting candidates so
            # another process cannot extend retention between preview and purge.
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                rows = self._connection.execute(
                    """
                    SELECT * FROM archive_items
                    WHERE expires_at IS NOT NULL AND expires_at <= ?
                    ORDER BY expires_at, path
                    """,
                    (timestamp,),
                ).fetchall()
                expired = [self._record(row) for row in rows]
                if dry_run:
                    self._connection.rollback()
                    return {
                        "status": "preview",
                        "count": len(expired),
                        "items": expired,
                        "source_files_deleted": 0,
                    }

                for item in expired:
                    self._event(
                        "expired_index_record_purged",
                        item["path"],
                        {"sha256": item["sha256"], "name": item["name"]},
                        timestamp,
                    )
                    self._connection.execute(
                        "DELETE FROM archive_items WHERE path = ?", (item["path"],)
                    )
                self._connection.commit()
                for item in expired:
                    self._drop_memory_content(item["path"])
            except Exception:
                self._connection.rollback()
                raise

        return {
            "status": "purged",
            "count": len(expired),
            "items": expired,
            "source_files_deleted": 0,
        }

    def remove(self, path) -> bool:
        """Remove one index record without touching its source file."""
        resolved = self._path_for_record(path)
        if resolved is None:
            return False
        key = str(resolved)
        now = _iso()
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT name, sha256 FROM archive_items WHERE path = ?", (key,)
            ).fetchone()
            if row is None:
                return False
            self._event(
                "index_record_removed", key,
                {"name": row["name"], "sha256": row["sha256"]}, now,
            )
            self._connection.execute("DELETE FROM archive_items WHERE path = ?", (key,))
        self._drop_memory_content(key)
        return True

    def events(self, limit: int = 100) -> list[dict]:
        if isinstance(limit, bool):
            raise ValueError("limit must be an integer.")
        limit = max(1, min(int(limit), 1000))
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM archive_events ORDER BY seq DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            {
                "seq": int(row["seq"]),
                "event_type": row["event_type"],
                "path": row["path"],
                "details": json.loads(row["details_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def stats(self, now=None) -> dict:
        with self._lock:
            row = self._connection.execute(
                """
                SELECT COUNT(*) AS files, COALESCE(SUM(size), 0) AS total_size,
                       SUM(CASE WHEN expires_at IS NOT NULL AND expires_at <= ? THEN 1 ELSE 0 END)
                           AS expired_files
                FROM archive_items
                """,
                (_iso(now),),
            ).fetchone()
        with self._lock:
            content_rows = self._connection.execute(
                "SELECT content_text, content_protection_version FROM archive_content"
            ).fetchall()
        readable_lengths = [
            len(value)
            for content_row in content_rows
            if (value := self._decode_content(
                content_row["content_text"], content_row["content_protection_version"]
            )) is not None
        ]
        return {
            "files": int(row["files"]),
            "total_size": int(row["total_size"]),
            "expired_files": int(row["expired_files"] or 0),
            "content_indexed_files": len(content_rows),
            "indexed_text_chars": sum(readable_lengths),
            "content_protection_available": bool(self._content_protection_ready),
        }

    def merge_from_database(self, source_path) -> dict:
        """Safely merge an older ArchiveIndex SQLite file without modifying it.

        Imports metadata, audit events, retention policy, and valid extracted
        text when its source-file SHA-256 still matches the merged record.
        The source database is opened read-only and retained as a rollback copy.
        """
        source = Path(source_path).expanduser()
        try:
            source = source.resolve(strict=True)
            source_stat = source.stat()
        except (OSError, RuntimeError, ValueError):
            return {"status": "source_not_found", "items_imported": 0, "events_imported": 0}
        if not source.is_file():
            return {"status": "source_not_found", "items_imported": 0, "events_imported": 0}

        destination = (
            None if self._database_path == ":memory:"
            else Path(self._database_path).expanduser().resolve(strict=False)
        )
        if destination is not None and source == destination:
            return {"status": "same_database", "items_imported": 0, "events_imported": 0}

        wal_path = Path(str(source) + "-wal")
        try:
            wal_stat = wal_path.stat()
            # يُعدّ ملف WAL فارغ (صفر بايت) أثرًا عابرًا لفتح المصدر للقراءة،
            # لا تغييرًا حقيقيًا في المحتوى — وإلا تتعذر مطابقة علامة الاستيراد.
            wal_identity = (
                f"{wal_stat.st_size}|{wal_stat.st_mtime_ns}" if wal_stat.st_size else "no-wal"
            )
        except OSError:
            wal_identity = "no-wal"
        source_identity = (
            f"{source}|{source_stat.st_size}|{source_stat.st_mtime_ns}|{wal_identity}"
        )
        marker_key = "legacy_import:" + hashlib.sha256(source_identity.encode("utf-8")).hexdigest()
        source_uri = source.as_uri() + "?mode=ro"
        source_db = sqlite3.connect(source_uri, uri=True, timeout=10)
        source_db.row_factory = sqlite3.Row
        try:
            tables = {
                row[0] for row in source_db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if "archive_items" not in tables:
                return {
                    "status": "source_schema_unrecognized",
                    "items_imported": 0,
                    "events_imported": 0,
                }

            item_columns = {
                row[1] for row in source_db.execute("PRAGMA table_info(archive_items)")
            }
            required_columns = {
                "path", "name", "size", "sha256", "tags_json",
                "indexed_at", "modified_at", "expires_at",
            }
            if not required_columns.issubset(item_columns):
                return {
                    "status": "source_schema_unrecognized",
                    "items_imported": 0,
                    "events_imported": 0,
                }
            source_items = source_db.execute(
                """
                SELECT path, name, size, sha256, tags_json, indexed_at,
                       modified_at, expires_at
                FROM archive_items ORDER BY path
                """
            ).fetchall()
            source_events = []
            if "archive_events" in tables:
                event_columns = {
                    row[1] for row in source_db.execute("PRAGMA table_info(archive_events)")
                }
                if {"seq", "event_type", "path", "details_json", "created_at"}.issubset(event_columns):
                    source_events = source_db.execute(
                        """
                        SELECT seq, event_type, path, details_json, created_at
                        FROM archive_events ORDER BY seq
                        """
                    ).fetchall()

            source_policy = None
            if "archive_settings" in tables:
                policy_row = source_db.execute(
                    "SELECT value FROM archive_settings WHERE key='retention_days'"
                ).fetchone()
                if policy_row is not None:
                    try:
                        source_policy = json.loads(policy_row["value"])
                        self._validate_retention(source_policy)
                    except (TypeError, ValueError, json.JSONDecodeError):
                        raise ValueError(
                            "Source archive database contains an invalid retention policy."
                        ) from None

            source_content = []
            if "archive_content" in tables:
                content_columns = {
                    row[1] for row in source_db.execute("PRAGMA table_info(archive_content)")
                }
                if {"path", "content_text", "content_sha256", "extracted_at"}.issubset(content_columns):
                    protection_column = (
                        "content_protection_version"
                        if "content_protection_version" in content_columns
                        else "0 AS content_protection_version"
                    )
                    source_content = source_db.execute(
                        f"""
                        SELECT path, content_text, content_sha256, extracted_at,
                               {protection_column}
                        FROM archive_content ORDER BY path
                        """
                    ).fetchall()
        finally:
            source_db.close()

        items_imported = 0
        events_imported = 0
        content_imported = 0
        content_protection_blocked = False
        memory_content_updates: list[tuple[str, str]] = []
        content_marker_key = marker_key + ":content"
        with self._lock, self._connection:
            marker = self._connection.execute(
                "SELECT value FROM archive_settings WHERE key = ?", (marker_key,)
            ).fetchone()
            content_marker = self._connection.execute(
                "SELECT value FROM archive_settings WHERE key = ?", (content_marker_key,)
            ).fetchone()
            metadata_already_imported = marker is not None
            if metadata_already_imported and content_marker is not None:
                return {
                    "status": "already_imported",
                    "items_imported": 0,
                    "events_imported": 0,
                    "content_imported": 0,
                }

            source_digests = {
                str(row["path"]): str(row["sha256"] or "")
                for row in source_items
            }

            # Metadata and audit events are imported once. Content uses its own
            # completion marker so a missing DPAPI provider never blocks a later
            # retry of legacy text from the preserved read-only source database.
            if not metadata_already_imported:
                existing_policy = self._connection.execute(
                    "SELECT value FROM archive_settings WHERE key='retention_days'"
                ).fetchone()
                if existing_policy is None and source_policy is not None:
                    self.retention_days = source_policy
                    self._connection.execute(
                        "INSERT INTO archive_settings(key, value) VALUES ('retention_days', ?)",
                        (json.dumps(source_policy),),
                    )
                    existing_items = self._connection.execute(
                        "SELECT path, indexed_at FROM archive_items"
                    ).fetchall()
                    for item in existing_items:
                        self._connection.execute(
                            "UPDATE archive_items SET expires_at = ? WHERE path = ?",
                            (_expires_at(item["indexed_at"], source_policy), item["path"]),
                        )

                for source_row in source_items:
                    path = str(source_row["path"])
                    source_digest = source_digests[path]
                    existing = self._connection.execute(
                        "SELECT * FROM archive_items WHERE path = ?", (path,)
                    ).fetchone()
                    try:
                        source_tags = _normalise_tags(json.loads(source_row["tags_json"] or "[]"))
                    except (TypeError, ValueError, json.JSONDecodeError):
                        source_tags = []

                    if existing is None:
                        indexed_at = str(source_row["indexed_at"] or _iso())
                        expires_at = (
                            _expires_at(indexed_at, self.retention_days)
                            if self.retention_days is not None
                            else source_row["expires_at"]
                        )
                        self._connection.execute(
                            """
                            INSERT INTO archive_items
                                (path, name, size, sha256, tags_json, indexed_at,
                                 modified_at, expires_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                path, str(source_row["name"]), max(0, int(source_row["size"])),
                                source_digest, json.dumps(source_tags, ensure_ascii=False),
                                indexed_at, str(source_row["modified_at"] or indexed_at), expires_at,
                            ),
                        )
                        items_imported += 1
                        continue

                    try:
                        current_tags = _normalise_tags(json.loads(existing["tags_json"] or "[]"))
                    except (TypeError, ValueError, json.JSONDecodeError):
                        current_tags = []
                    merged_tags = _normalise_tags(current_tags + source_tags)
                    source_is_newer = str(source_row["modified_at"] or "") > str(existing["modified_at"] or "")
                    chosen = source_row if source_is_newer else existing
                    indexed_candidates = [
                        str(value) for value in (existing["indexed_at"], source_row["indexed_at"]) if value
                    ]
                    indexed_at = min(indexed_candidates) if indexed_candidates else _iso()
                    expires_at = (
                        _expires_at(indexed_at, self.retention_days)
                        if self.retention_days is not None
                        else (existing["expires_at"] or source_row["expires_at"])
                    )
                    self._connection.execute(
                        """
                        UPDATE archive_items
                        SET name = ?, size = ?, sha256 = ?, tags_json = ?,
                            indexed_at = ?, modified_at = ?, expires_at = ?
                        WHERE path = ?
                        """,
                        (
                            str(chosen["name"]), max(0, int(chosen["size"])), str(chosen["sha256"]),
                            json.dumps(merged_tags, ensure_ascii=False), indexed_at,
                            str(chosen["modified_at"]), expires_at, path,
                        ),
                    )
                    items_imported += 1

                for event in source_events:
                    try:
                        details = json.loads(event["details_json"] or "{}")
                    except (TypeError, ValueError, json.JSONDecodeError):
                        details = {"raw_details": str(event["details_json"] or "")[:2000]}
                    self._event(
                        "legacy_import:" + str(event["event_type"])[:120],
                        event["path"],
                        {
                            "source_database": str(source),
                            "source_sequence": int(event["seq"]),
                            "source_details": details,
                        },
                        str(event["created_at"] or _iso()),
                    )
                    events_imported += 1

                self._connection.execute(
                    "INSERT INTO archive_settings(key, value) VALUES (?, ?)",
                    (
                        marker_key,
                        json.dumps(
                            {
                                "source": str(source),
                                "source_size": int(source_stat.st_size),
                                "source_mtime_ns": int(source_stat.st_mtime_ns),
                                "items_imported": items_imported,
                                "events_imported": events_imported,
                                "content_imported": 0,
                                "imported_at": _iso(),
                            },
                            ensure_ascii=False,
                            sort_keys=True,
                        ),
                    ),
                )
                self._event(
                    "legacy_archive_database_merged",
                    None,
                    {
                        "source_database": str(source),
                        "items_imported": items_imported,
                        "events_imported": events_imported,
                        "content_imported": 0,
                        "content_pending_protection": bool(source_content),
                    },
                    _iso(),
                )

            if content_marker is None:
                if (
                    source_content
                    and self._database_path != ":memory:"
                    and not self._content_protection_ready
                ):
                    content_protection_blocked = True
                else:
                    # Import text only when it is intact and belongs to the file
                    # revision that won the metadata merge. Never resurrect stale content.
                    for content_row in source_content:
                        path = str(content_row["path"])
                        text_value = content_row["content_text"]
                        if not isinstance(text_value, str):
                            continue
                        source_protection_version = int(
                            content_row["content_protection_version"] or 0
                        )
                        clean = self._decode_content(
                            text_value,
                            source_protection_version,
                            allow_legacy=source_protection_version == 0,
                        )
                        if clean is None:
                            # An encrypted source may belong to another Windows
                            # profile. Keep the source and retry if the owning
                            # profile/provider becomes available.
                            if source_protection_version == 1:
                                content_protection_blocked = True
                            continue
                        clean = clean.strip()
                        if not clean or len(clean) > MAX_CONTENT_CHARS:
                            continue
                        content_digest = hashlib.sha256(clean.encode("utf-8")).hexdigest()
                        if str(content_row["content_sha256"] or "") != content_digest:
                            continue
                        source_digest = source_digests.get(path)
                        target = self._connection.execute(
                            "SELECT sha256 FROM archive_items WHERE path = ?", (path,)
                        ).fetchone()
                        if target is None or source_digest != str(target["sha256"]):
                            continue
                        try:
                            stored_text = self._encode_content(clean)
                            stored_search = self._encode_content(clean.casefold())
                        except Exception:
                            content_protection_blocked = True
                            continue
                        self._connection.execute(
                            """
                            INSERT INTO archive_content
                                (path, content_text, content_search, content_sha256, extracted_at,
                                 content_protection_version)
                            VALUES (?, ?, ?, ?, ?, ?)
                            ON CONFLICT(path) DO NOTHING
                            """,
                            (
                                path, stored_text, stored_search, content_digest,
                                str(content_row["extracted_at"] or _iso()),
                                0 if self._database_path == ":memory:" else 1,
                            ),
                        )
                        if self._connection.execute(
                            "SELECT changes()"
                        ).fetchone()[0]:
                            content_imported += 1
                            memory_content_updates.append((path, clean))

                if not content_protection_blocked:
                    self._connection.execute(
                        "INSERT INTO archive_settings(key, value) VALUES (?, ?)",
                        (
                            content_marker_key,
                            json.dumps(
                                {
                                    "source": str(source),
                                    "content_rows_seen": len(source_content),
                                    "content_imported": content_imported,
                                    "completed_at": _iso(),
                                },
                                ensure_ascii=False,
                                sort_keys=True,
                            ),
                        ),
                    )

        for imported_path, imported_text in memory_content_updates:
            self._cache_memory_content(
                imported_path, imported_text, imported_text.casefold()
            )

        if content_protection_blocked:
            return {
                "status": "content_pending_protection",
                "items_imported": items_imported,
                "events_imported": events_imported,
                "content_imported": content_imported,
                "source_database_preserved": True,
            }
        return {
            "status": "merged",
            "items_imported": items_imported,
            "events_imported": events_imported,
            "content_imported": content_imported,
            "source_database_preserved": True,
        }

    def close(self):
        with self._lock:
            if self._memory_search_connection is not None:
                self._memory_search_connection.close()
                self._memory_search_connection = None
            self._connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


__all__ = [
    "CHUNK", "MAX_CONTENT_CHARS", "FEATURE_ID", "FEATURE_NAME", "ArchiveIndex", "hash_file",
]
