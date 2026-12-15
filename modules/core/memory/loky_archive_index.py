"""Catalog feature: LOKY-047 (الأرشيف الذكي).

A local archive ledger with optional SQLite persistence, SHA-256 deduplication,
tags, allow-listed roots, an append-only audit trail, and metadata-only retention.

The module never moves or deletes source files. Expiry and purge operate on index
records only; deleting a user's original file is deliberately outside this API.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

FEATURE_ID = "LOKY-047"
FEATURE_NAME = "الأرشيف الذكي"
CHUNK = 1 << 20
MAX_CONTENT_CHARS = 120_000
_MAX_TAGS = 64
_MAX_TAG_CHARS = 128
_MAX_RETENTION_DAYS = 36500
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

    A purge removes only metadata rows. Original files are never unlinked.
    """

    def __init__(self, database_path=None, *, allowed_roots=(), retention_days=_UNSET):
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
        if self._database_path != ":memory:":
            self._connection.execute("PRAGMA journal_mode = WAL")
        self._create_schema()
        self._fts5_available = self._initialize_content_search()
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
            """
        )

    def _initialize_content_search(self) -> bool:
        """Create a local FTS5 index when SQLite supports it; keep safe fallback search."""
        try:
            with self._lock, self._connection:
                self._connection.execute(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS archive_content_fts
                    USING fts5(path UNINDEXED, content_search, tokenize='unicode61')
                    """
                )
                self._connection.executescript(
                    """
                    CREATE TRIGGER IF NOT EXISTS archive_content_fts_insert
                    AFTER INSERT ON archive_content BEGIN
                        INSERT INTO archive_content_fts(path, content_search)
                        VALUES (new.path, new.content_search);
                    END;
                    CREATE TRIGGER IF NOT EXISTS archive_content_fts_delete
                    AFTER DELETE ON archive_content BEGIN
                        DELETE FROM archive_content_fts WHERE path = old.path;
                    END;
                    CREATE TRIGGER IF NOT EXISTS archive_content_fts_update
                    AFTER UPDATE ON archive_content BEGIN
                        DELETE FROM archive_content_fts WHERE path = old.path;
                        INSERT INTO archive_content_fts(path, content_search)
                        VALUES (new.path, new.content_search);
                    END;
                    """
                )
                # Rebuild from the canonical content table. This also upgrades
                # databases created before the FTS5 table was introduced.
                self._connection.execute("DELETE FROM archive_content_fts")
                self._connection.execute(
                    """
                    INSERT INTO archive_content_fts(path, content_search)
                    SELECT path, content_search FROM archive_content
                    """
                )
            return True
        except sqlite3.OperationalError:
            # Some SQLite builds omit FTS5. The archive remains functional with
            # the bounded, parameterized substring-search fallback below.
            return False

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

        key = str(resolved)
        digest = hashlib.sha256(clean.encode("utf-8")).hexdigest()
        normalized = clean.casefold()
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
                    (path, content_text, content_search, content_sha256, extracted_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    content_text=excluded.content_text,
                    content_search=excluded.content_search,
                    content_sha256=excluded.content_sha256,
                    extracted_at=excluded.extracted_at
                """,
                (key, clean, normalized, digest, now),
            )
            self._event(
                "content_indexed" if previous is None else "content_refreshed",
                key,
                {"content_sha256": digest, "content_chars": len(clean)},
                now,
            )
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
                "SELECT content_text FROM archive_content WHERE path = ?",
                (str(resolved),),
            ).fetchone()
        return str(row["content_text"]) if row else None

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
            content_rows = self._connection.execute(
                "SELECT path, length(content_text) AS content_chars FROM archive_content"
            ).fetchall()
            content_meta = {
                str(row["path"]): int(row["content_chars"] or 0)
                for row in content_rows
            }
            content_matches = set()
            if needle:
                if self._fts5_available:
                    phrase = '"' + needle.replace('"', '""') + '"'
                    try:
                        content_matches = {
                            str(row["path"])
                            for row in self._connection.execute(
                                "SELECT path FROM archive_content_fts WHERE archive_content_fts MATCH ?",
                                (phrase,),
                            ).fetchall()
                        }
                    except sqlite3.OperationalError:
                        # User input can contain FTS operators or malformed
                        # quoting. Fall back to literal substring matching.
                        content_matches = {
                            str(row["path"])
                            for row in self._connection.execute(
                                "SELECT path FROM archive_content WHERE instr(content_search, ?) > 0",
                                (needle,),
                            ).fetchall()
                        }
                else:
                    content_matches = {
                        str(row["path"])
                        for row in self._connection.execute(
                            "SELECT path FROM archive_content WHERE instr(content_search, ?) > 0",
                            (needle,),
                        ).fetchall()
                    }
        now_text = _iso(now)
        wanted_tag = str(tag).strip() if tag is not None else None
        result = []
        for row in rows:
            item = self._record(row)
            indexed_chars = content_meta.get(item["path"], 0)
            item["content_indexed"] = indexed_chars > 0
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
            content_row = self._connection.execute(
                "SELECT COUNT(*) AS files, COALESCE(SUM(length(content_text)), 0) AS chars FROM archive_content"
            ).fetchone()
        return {
            "files": int(row["files"]),
            "total_size": int(row["total_size"]),
            "expired_files": int(row["expired_files"] or 0),
            "content_indexed_files": int(content_row["files"]),
            "indexed_text_chars": int(content_row["chars"]),
        }

    def close(self):
        with self._lock:
            self._connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


__all__ = [
    "CHUNK", "MAX_CONTENT_CHARS", "FEATURE_ID", "FEATURE_NAME", "ArchiveIndex", "hash_file",
]
