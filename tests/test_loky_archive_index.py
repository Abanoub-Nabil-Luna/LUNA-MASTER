# -*- coding: utf-8 -*-
"""Tests for the persistent LOKY-047 archive ledger and protected text indexing."""
from __future__ import annotations

import hashlib
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for candidate in (str(REPO), str(CORE)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import loky_archive_index as lai  # noqa: E402


class FakeContentProtector:
    """Deterministic test-only protector; never used by the application."""

    def protect(self, data: bytes) -> bytes:
        return b"test-protected:" + bytes(data)[::-1]

    def unprotect(self, data: bytes) -> bytes:
        prefix = b"test-protected:"
        if not data.startswith(prefix):
            raise ValueError("invalid test ciphertext")
        return data[len(prefix):][::-1]


_TEST_PROTECTOR = FakeContentProtector()


def _write(tmp_path, name, content: bytes):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path



def test_windows_dpapi_is_unavailable_off_windows():
    from modules.foundation.local_protection import (
        LocalProtectionUnavailable,
        WindowsDpapiProtector,
    )
    if os.name != "nt":
        with pytest.raises(LocalProtectionUnavailable):
            WindowsDpapiProtector()


@pytest.mark.skipif(os.name != "nt", reason="Windows DPAPI is available only on Windows")
def test_windows_dpapi_round_trips_archive_text():
    from modules.foundation.local_protection import WindowsDpapiProtector

    protector = WindowsDpapiProtector()
    value = "اختبار نص عربي خاص داخل أرشيف VEIO"
    encrypted = protector.protect(value.encode("utf-8"))
    assert encrypted != value.encode("utf-8")
    assert protector.unprotect(encrypted).decode("utf-8") == value


def test_feature_identity():
    assert "LOKY-047" in (lai.__doc__ or "")


def test_hash_file_is_deterministic_and_chunk_size_is_validated(tmp_path):
    first = _write(tmp_path, "a.bin", b"VEIO" * 1000)
    second = _write(tmp_path, "b.bin", b"VEIO" * 999)
    assert lai.hash_file(first) == lai.hash_file(first)
    assert lai.hash_file(first) != lai.hash_file(second)
    with pytest.raises(ValueError):
        lai.hash_file(first, chunk_size=0)


def test_index_tags_search_and_duplicate_detection(tmp_path):
    index = lai.ArchiveIndex()
    first = _write(tmp_path, "a.txt", b"same")
    second = _write(tmp_path, "b.txt", b"same")
    third = _write(tmp_path, "c.txt", b"different")

    assert index.index_file(first, tags=["تقارير", " مهم "])["status"] == "ok"
    assert index.index_file(second, tags=["تقارير"])["status"] == "ok"
    assert index.index_file(third)["status"] == "ok"
    assert [item["name"] for item in index.find_by_tag("مهم")] == ["a.txt"]
    assert [item["name"] for item in index.list_items(query="c.txt")] == ["c.txt"]
    assert len(index.find_duplicates()) == 1
    assert len(index.find_duplicates()[0]) == 2
    assert index.stats()["files"] == 3
    index.close()


def test_missing_file_and_hash_mismatch_are_honest(tmp_path):
    index = lai.ArchiveIndex()
    assert index.index_file(tmp_path / "missing.pdf")["status"] == "error_file_not_found"
    path = _write(tmp_path, "document.txt", b"document")
    assert index.index_file(path, sha256="0" * 64)["status"] == "error_sha256_mismatch"
    assert index.index_file(path, sha256="not-a-digest")["status"] == "error_invalid_sha256"
    index.close()


def test_allowlisted_roots_reject_path_escape_and_symbolic_links(tmp_path):
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = _write(tmp_path, "outside.txt", b"outside")
    inside = _write(allowed, "inside.txt", b"inside")

    index = lai.ArchiveIndex(allowed_roots=[allowed])
    assert index.index_file(outside)["status"] == "error_path_outside_allowed_roots"
    assert index.index_file(inside)["status"] == "ok"

    link = allowed / "outside-link.txt"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        index.close()
        return
    assert index.index_file(link)["status"] == "error_symbolic_link"
    index.close()


def test_sqlite_persistence_restores_records_tags_and_events(tmp_path):
    database = tmp_path / "archive" / "archive.sqlite3"
    source = _write(tmp_path, "files/report.pdf", b"persistent report")

    first = lai.ArchiveIndex(database, allowed_roots=[tmp_path])
    first.index_file(source, tags=["work", "important"])
    original = first.get_item(source)
    first.close()

    reopened = lai.ArchiveIndex(database, allowed_roots=[tmp_path])
    restored = reopened.get_item(source)
    assert restored is not None
    assert restored["sha256"] == original["sha256"]
    assert restored["tags"] == ["important", "work"]
    assert [event["event_type"] for event in reopened.events()] == ["item_indexed"]
    reopened.close()


def test_index_refresh_preserves_original_index_time_and_tags(tmp_path):
    source = _write(tmp_path, "notes.txt", b"version one")
    index = lai.ArchiveIndex()
    index.index_file(source, tags=["notes"])
    original = index.get_item(source)

    source.write_bytes(b"version two, now longer")
    index.index_file(source)
    refreshed = index.get_item(source)

    assert refreshed["indexed_at"] == original["indexed_at"]
    assert refreshed["tags"] == ["notes"]
    assert refreshed["sha256"] != original["sha256"]
    assert index.events()[0]["event_type"] == "item_refreshed"
    index.close()


def test_tag_updates_are_audited(tmp_path):
    source = _write(tmp_path, "tagged.txt", b"tagged")
    index = lai.ArchiveIndex()
    index.index_file(source, tags=["old"])
    assert index.update_tags(source, ["new", "new", "  "]) is True
    assert index.find_by_tag("old") == []
    assert [item["name"] for item in index.find_by_tag("new")] == ["tagged.txt"]
    assert index.events()[0]["event_type"] == "item_tags_updated"
    index.close()


def test_retention_preview_and_purge_remove_metadata_only(tmp_path):
    database = tmp_path / "archive.sqlite3"
    source = _write(tmp_path, "retained/original.txt", b"keep original bytes")
    index = lai.ArchiveIndex(database, allowed_roots=[tmp_path], retention_days=1)
    index.index_file(source, tags=["retention"])

    future = datetime.now(timezone.utc) + timedelta(days=2)
    assert len(index.expired_items(future)) == 1
    preview = index.purge_expired(future)
    assert preview["status"] == "preview"
    assert preview["count"] == 1
    assert preview["source_files_deleted"] == 0
    assert index.get_item(source) is not None

    result = index.purge_expired(future, dry_run=False)
    assert result["status"] == "purged"
    assert result["count"] == 1
    assert result["source_files_deleted"] == 0
    assert index.get_item(source) is None
    assert source.read_bytes() == b"keep original bytes"
    assert index.events()[0]["event_type"] == "expired_index_record_purged"
    index.close()

    connection = sqlite3.connect(database)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        connection.execute("UPDATE archive_events SET event_type='tampered' WHERE seq=1")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        connection.execute("DELETE FROM archive_events")
    connection.close()


def test_retention_policy_can_be_changed_or_disabled(tmp_path):
    source = _write(tmp_path, "policy.txt", b"policy")
    index = lai.ArchiveIndex(retention_days=10)
    index.index_file(source)
    assert index.set_retention_policy(2) == 1
    assert index.get_item(source)["expires_at"] is not None
    assert index.set_retention_policy(None) == 1
    assert index.get_item(source)["expires_at"] is None
    with pytest.raises(ValueError):
        index.set_retention_policy(0)
    index.close()



def test_retention_policy_persists_across_restarts(tmp_path):
    database = tmp_path / "archive.sqlite3"
    first_file = _write(tmp_path, "first.txt", b"first")
    second_file = _write(tmp_path, "second.txt", b"second")

    first = lai.ArchiveIndex(database, retention_days=3)
    first.index_file(first_file)
    first.close()

    reopened = lai.ArchiveIndex(database)
    assert reopened.retention_days == 3
    second = reopened.index_file(second_file)
    assert second["status"] == "ok"
    assert reopened.get_item(second_file)["expires_at"] is not None
    reopened.close()

    disabled = lai.ArchiveIndex(database, retention_days=None)
    assert disabled.retention_days is None
    assert disabled.get_item(first_file)["expires_at"] is None
    disabled.close()


def test_corrupt_persisted_retention_policy_fails_closed(tmp_path):
    database = tmp_path / "archive.sqlite3"
    first = lai.ArchiveIndex(database, retention_days=7)
    first.close()

    connection = sqlite3.connect(database)
    connection.execute(
        "UPDATE archive_settings SET value = ? WHERE key = 'retention_days'",
        ('{"unexpected": true}',),
    )
    connection.commit()
    connection.close()

    with pytest.raises(ValueError, match="Stored archive retention policy is invalid"):
        lai.ArchiveIndex(database)



def test_archive_content_search_persists_and_cascades_with_archive_record(tmp_path):
    database = tmp_path / "archive.sqlite3"
    source = _write(tmp_path, "lecture.txt", b"source file bytes")
    first = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    first.index_file(source, tags=["study"])
    indexed = first.index_content(source, "الخلية النباتية تحتوي على جدار خلوي وبلاستيدات خضراء")
    assert indexed["status"] == "ok"
    assert indexed["content_chars"] > 0
    rows = first.list_items(query="بلاستيدات")
    assert len(rows) == 1
    assert rows[0]["content_indexed"] is True
    assert first.get_indexed_content(source).startswith("الخلية النباتية")
    assert source.read_bytes() == b"source file bytes"
    first.close()

    reopened = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    assert len(reopened.list_items(query="جدار خلوي")) == 1
    assert reopened.stats()["content_indexed_files"] == 1
    assert reopened.stats()["indexed_text_chars"] == len("الخلية النباتية تحتوي على جدار خلوي وبلاستيدات خضراء")
    assert reopened.stats()["content_protection_available"] is True
    assert reopened.remove(source) is True
    assert reopened.get_indexed_content(source) is None
    assert reopened.list_items(query="بلاستيدات") == []
    assert source.read_bytes() == b"source file bytes"
    reopened.close()




def test_persistent_archive_text_is_encrypted_in_both_storage_columns(tmp_path):
    database = tmp_path / "protected.sqlite3"
    source = _write(tmp_path, "private.txt", b"private source")
    secret = "PRIVATE_ARCHIVE_CONTENT_MUST_NOT_BE_PLAINTEXT"
    index = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    index.index_file(source)
    assert index.index_content(source, secret)["status"] == "ok"
    assert index.get_indexed_content(source) == secret
    assert len(index.list_items(query="ARCHIVE_CONTENT")) == 1
    index.close()

    connection = sqlite3.connect(database)
    try:
        text_value, search_value, protection_version = connection.execute(
            "SELECT content_text, content_search, content_protection_version FROM archive_content"
        ).fetchone()
        assert text_value.startswith("veio-protected-v1:")
        assert protection_version == 1
        assert search_value.startswith("veio-protected-v1:")
        assert secret not in text_value and secret.casefold() not in search_value
    finally:
        connection.close()
    assert secret.encode("utf-8") not in database.read_bytes()


def test_persistent_archive_refuses_plaintext_when_no_protector_is_available(tmp_path):
    database = tmp_path / "no-protection.sqlite3"
    source = _write(tmp_path, "private.txt", b"private source")
    index = lai.ArchiveIndex(database, content_protector=False)
    index.index_file(source)
    assert index.content_protection_error == "protector_unavailable"
    assert index.has_unprotected_persistent_content is False
    result = index.index_content(source, "must not be stored in plaintext")
    assert result["status"] == "error_content_protection_unavailable"
    assert index.get_indexed_content(source) is None
    assert index.list_items(query="must not be stored") == []
    index.close()


def test_protected_database_is_unreadable_without_the_original_user_protector(tmp_path):
    database = tmp_path / "user-bound.sqlite3"
    source = _write(tmp_path, "user-bound.txt", b"source")
    secret = "USER_BOUND_PRIVATE_TEXT"
    writer = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    writer.index_file(source)
    assert writer.index_content(source, secret)["status"] == "ok"
    writer.close()

    reader_without_key = lai.ArchiveIndex(database, content_protector=False)
    assert reader_without_key.content_protection_available is False
    assert reader_without_key.get_indexed_content(source) is None
    assert reader_without_key.list_items(query=secret) == []
    assert reader_without_key.stats()["content_protection_available"] is False
    assert reader_without_key.stats()["content_indexed_files"] == 1
    reader_without_key.close()


def test_opening_legacy_plaintext_content_encrypts_and_compacts_the_database(tmp_path):
    database = tmp_path / "legacy-plain.sqlite3"
    source = _write(tmp_path, "legacy.txt", b"source")
    secret = "LEGACY_PLAINTEXT_ARCHIVE_SECRET"
    initial = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    initial.index_file(source)
    with initial._connection:
        initial._connection.execute(
            """
            INSERT INTO archive_content
                (path, content_text, content_search, content_sha256, extracted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(source.resolve()), secret, secret.casefold(),
                hashlib.sha256(secret.encode("utf-8")).hexdigest(),
                "2026-12-15T00:00:00+00:00",
            ),
        )
    initial.close()

    # A platform/account without a protector must expose the risk but never
    # return legacy plaintext; the original database remains unchanged.
    unprotected_reader = lai.ArchiveIndex(database, content_protector=False)
    assert unprotected_reader.has_unprotected_persistent_content is True
    assert unprotected_reader.get_indexed_content(source) is None
    unprotected_reader.close()

    reopened = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    assert reopened.get_indexed_content(source) == secret
    assert reopened.has_unprotected_persistent_content is False
    assert any(event["event_type"] == "legacy_archive_content_encrypted"
               for event in reopened.events(1000))
    reopened.close()
    for candidate in (database, Path(str(database) + "-wal")):
        if candidate.is_file():
            assert secret.encode("utf-8") not in candidate.read_bytes()


def test_legacy_plaintext_that_begins_with_protection_prefix_is_still_migrated(tmp_path):
    database = tmp_path / "prefix-collision.sqlite3"
    source = _write(tmp_path, "prefix-collision.txt", b"source")
    legacy_text = "veio-protected-v1:this is genuine legacy plaintext, not ciphertext"
    initial = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    initial.index_file(source)
    with initial._connection:
        initial._connection.execute(
            """
            INSERT INTO archive_content
                (path, content_text, content_search, content_sha256, extracted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(source.resolve()), legacy_text, legacy_text.casefold(),
                hashlib.sha256(legacy_text.encode("utf-8")).hexdigest(),
                "2026-12-15T00:00:00+00:00",
            ),
        )
    initial.close()

    migrated = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    assert migrated.get_indexed_content(source) == legacy_text
    row = migrated._connection.execute(
        "SELECT content_protection_version, content_text FROM archive_content"
    ).fetchone()
    assert row["content_protection_version"] == 1
    assert row["content_text"] != legacy_text
    migrated.close()


def test_old_archive_schema_gets_additive_protection_version_migration(tmp_path):
    database = tmp_path / "old-schema.sqlite3"
    source = _write(tmp_path, "old-schema.txt", b"source")
    legacy_text = "OLD_SCHEMA_PLAINTEXT_MUST_BE_MIGRATED"
    connection = sqlite3.connect(database)
    connection.executescript(
        """
        CREATE TABLE archive_items (
            path TEXT PRIMARY KEY, name TEXT NOT NULL, size INTEGER NOT NULL,
            sha256 TEXT NOT NULL, tags_json TEXT NOT NULL, indexed_at TEXT NOT NULL,
            modified_at TEXT NOT NULL, expires_at TEXT
        );
        CREATE TABLE archive_content (
            path TEXT PRIMARY KEY, content_text TEXT NOT NULL,
            content_search TEXT NOT NULL, content_sha256 TEXT NOT NULL,
            extracted_at TEXT NOT NULL,
            FOREIGN KEY(path) REFERENCES archive_items(path) ON DELETE CASCADE
        );
        """
    )
    digest = lai.hash_file(source)
    now = "2026-12-15T00:00:00+00:00"
    connection.execute(
        "INSERT INTO archive_items VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (str(source.resolve()), source.name, source.stat().st_size, digest, "[]", now, now, None),
    )
    connection.execute(
        "INSERT INTO archive_content VALUES (?, ?, ?, ?, ?)",
        (
            str(source.resolve()), legacy_text, legacy_text.casefold(),
            hashlib.sha256(legacy_text.encode("utf-8")).hexdigest(), now,
        ),
    )
    connection.commit()
    connection.close()

    migrated = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    assert migrated.get_indexed_content(source) == legacy_text
    columns = {
        row[1] for row in migrated._connection.execute(
            "PRAGMA table_info(archive_content)"
        ).fetchall()
    }
    assert "content_protection_version" in columns
    assert migrated.has_unprotected_persistent_content is False
    migrated.close()



def test_protected_content_search_uses_ephemeral_fts_and_never_persists_plaintext(tmp_path):
    database = tmp_path / "protected-search.sqlite3"
    source = _write(tmp_path, "private-search.txt", b"original source bytes")
    secret = "A unique document phrase: supercalifragilistic archive indexing."
    index = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    index.index_file(source)
    assert index.index_content(source, secret)["status"] == "ok"

    # Trigram search preserves substring matching inside a token, not only
    # whole-word matching. The same query also works through the literal fallback.
    assert [row["name"] for row in index.list_items(query="califragilistic ar")] == [
        "private-search.txt"
    ]
    if index._memory_search_connection is not None:
        assert index._memory_search_connection.execute(
            "SELECT COUNT(*) FROM archive_content_fts WHERE content_search MATCH ?",
            ('"califragilistic ar"',),
        ).fetchone()[0] == 1
        memory_index = index._memory_search_connection
        index._memory_search_connection = None
        assert [row["name"] for row in index.list_items(query="califragilistic ar")] == [
            "private-search.txt"
        ]
        memory_index.close()
        index._initialize_memory_content_search()

    persistent_tables = {
        row[0] for row in index._connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    assert "archive_content_fts" not in persistent_tables
    index.close()

    raw_database = database.read_bytes()
    assert secret.encode("utf-8") not in raw_database
    assert secret.casefold().encode("utf-8") not in raw_database

    reopened = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    assert [row["name"] for row in reopened.list_items(query="califragilistic")] == [
        "private-search.txt"
    ]
    assert reopened.get_indexed_content(source) == secret
    reopened.remove(source)
    assert reopened.list_items(query="califragilistic") == []
    assert source.read_bytes() == b"original source bytes"
    reopened.close()




def test_memory_search_index_obeys_ram_budget_and_falls_back_to_decryption(tmp_path, monkeypatch):
    monkeypatch.setattr(lai, "MAX_MEMORY_SEARCH_CHARS", 8)
    database = tmp_path / "budgeted-search.sqlite3"
    source = _write(tmp_path, "budgeted.txt", b"source")
    index = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    index.index_file(source)
    secret = "a searchable phrase larger than the memory FTS budget"
    assert index.index_content(source, secret)["status"] == "ok"
    assert index._memory_search_disabled_due_to_size is True
    assert index._memory_search_connection is None
    assert [row["name"] for row in index.list_items(query="searchable phrase")] == [
        "budgeted.txt"
    ]
    index.close()



def test_source_refresh_invalidates_stale_extracted_content(tmp_path):
    source = _write(tmp_path, "changed.txt", b"version one")
    index = lai.ArchiveIndex()
    index.index_file(source)
    index.index_content(source, "old searchable phrase")
    assert index.get_indexed_content(source) == "old searchable phrase"

    source.write_bytes(b"version two with new contents")
    index.index_file(source)

    assert index.get_indexed_content(source) is None
    assert index.list_items(query="old searchable phrase") == []
    assert any(event["event_type"] == "content_invalidated" for event in index.events())
    index.close()


def test_content_index_rejects_source_changed_after_metadata_archive(tmp_path):
    source = _write(tmp_path, "outdated.txt", b"version one")
    index = lai.ArchiveIndex()
    index.index_file(source)
    source.write_bytes(b"version two")
    result = index.index_content(source, "text extracted from old version")
    assert result["status"] == "error_source_changed_since_archive"
    assert index.get_indexed_content(source) is None
    index.close()


def test_archive_content_rejects_missing_empty_and_oversized_text(tmp_path):
    index = lai.ArchiveIndex()
    source = _write(tmp_path, "plain.txt", b"plain")
    assert index.index_content(source, "محتوى بلا سجل")["status"] == "error_archive_record_missing"
    index.index_file(source)
    assert index.index_content(source, "   ")["status"] == "error_empty_content"
    assert index.index_content(source, "x" * (lai.MAX_CONTENT_CHARS + 1))["status"] == "error_content_too_large"
    assert index.get_indexed_content(source) is None
    index.close()


def test_manual_remove_only_removes_the_index_record(tmp_path):
    source = _write(tmp_path, "manual.txt", b"source")
    index = lai.ArchiveIndex()
    index.index_file(source)
    assert index.remove(source) is True
    assert index.get_item(source) is None
    assert source.read_bytes() == b"source"
    assert index.events()[0]["event_type"] == "index_record_removed"
    index.close()


def test_merge_from_database_imports_metadata_events_retention_and_content_once(tmp_path):
    source_file = _write(tmp_path, "docs/legacy.txt", b"legacy source bytes")
    legacy_db = tmp_path / "lok_data" / "archive" / "archive.sqlite3"
    canonical_db = tmp_path / "lok_data" / "group13" / "archive_index.sqlite3"
    legacy_db.parent.mkdir(parents=True)
    canonical_db.parent.mkdir(parents=True)

    legacy = lai.ArchiveIndex(legacy_db, retention_days=21, content_protector=_TEST_PROTECTOR)
    assert legacy.index_file(source_file, tags=["legacy", "shared"])["status"] == "ok"
    assert legacy.index_content(source_file, "محتوى مستند قديم قابل للبحث")["status"] == "ok"
    legacy.close()

    destination = lai.ArchiveIndex(canonical_db, content_protector=_TEST_PROTECTOR)
    # Existing canonical rows retain their own tags while importing legacy tags.
    destination.index_file(source_file, tags=["canonical"])
    result = destination.merge_from_database(legacy_db)
    assert result["status"] == "merged"
    assert result["items_imported"] == 1
    assert result["content_imported"] == 1
    record = destination.get_item(source_file)
    assert set(record["tags"]) == {"canonical", "legacy", "shared"}
    assert destination.retention_days == 21
    assert destination.get_indexed_content(source_file) == "محتوى مستند قديم قابل للبحث"
    assert destination.list_items(query="مستند قديم")[0]["content_indexed"] is True
    assert any(e["event_type"] == "legacy_import:item_indexed" for e in destination.events(1000))
    assert legacy_db.is_file()
    assert source_file.read_bytes() == b"legacy source bytes"

    event_count = len(destination.events(1000))
    repeated = destination.merge_from_database(legacy_db)
    assert repeated["status"] == "already_imported"
    assert len(destination.events(1000)) == event_count
    destination.close()


def test_merge_from_database_encrypts_legacy_plaintext_in_destination(tmp_path):
    legacy_db = tmp_path / "legacy-plaintext.sqlite3"
    canonical_db = tmp_path / "canonical-protected.sqlite3"
    source = _write(tmp_path, "archive-source.txt", b"current file bytes")
    secret = "LEGACY_PLAINTEXT_MUST_BE_ENCRYPTED_ON_IMPORT"

    legacy = lai.ArchiveIndex(legacy_db, content_protector=_TEST_PROTECTOR)
    legacy.index_file(source)
    with legacy._connection:
        legacy._connection.execute(
            """
            INSERT INTO archive_content
                (path, content_text, content_search, content_sha256, extracted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(source.resolve()),
                secret,
                secret.casefold(),
                hashlib.sha256(secret.encode("utf-8")).hexdigest(),
                "2026-12-15T00:00:00+00:00",
            ),
        )
    legacy.close()

    target = lai.ArchiveIndex(canonical_db, content_protector=_TEST_PROTECTOR)
    result = target.merge_from_database(legacy_db)
    assert result["status"] == "merged"
    assert result["content_imported"] == 1
    assert target.get_indexed_content(source) == secret
    target.close()

    for candidate in (canonical_db, Path(str(canonical_db) + "-wal")):
        if candidate.is_file():
            assert secret.encode("utf-8") not in candidate.read_bytes()
    # The previous database remains a rollback source and may still contain its
    # historical plaintext row; migration never mutates the source database.
    assert legacy_db.is_file()



def test_legacy_content_import_retries_after_protection_becomes_available(tmp_path):
    legacy_db = tmp_path / "legacy-pending.sqlite3"
    canonical_db = tmp_path / "canonical-pending.sqlite3"
    source = _write(tmp_path, "pending-source.txt", b"source")
    secret = "TEXT_MUST_IMPORT_AFTER_DPAPI_IS_AVAILABLE"
    legacy = lai.ArchiveIndex(legacy_db, content_protector=_TEST_PROTECTOR)
    legacy.index_file(source)
    with legacy._connection:
        legacy._connection.execute(
            """
            INSERT INTO archive_content
                (path, content_text, content_search, content_sha256, extracted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(source.resolve()), secret, secret.casefold(),
                hashlib.sha256(secret.encode("utf-8")).hexdigest(),
                "2026-12-15T00:00:00+00:00",
            ),
        )
    legacy.close()

    without_protection = lai.ArchiveIndex(canonical_db, content_protector=False)
    first = without_protection.merge_from_database(legacy_db)
    assert first["status"] == "content_pending_protection"
    assert first["items_imported"] == 1
    assert first["content_imported"] == 0
    assert without_protection.get_indexed_content(source) is None
    event_count = len(without_protection.events(1000))
    without_protection.close()

    with_protection = lai.ArchiveIndex(canonical_db, content_protector=_TEST_PROTECTOR)
    second = with_protection.merge_from_database(legacy_db)
    assert second["status"] == "merged"
    assert second["items_imported"] == 0
    assert second["events_imported"] == 0
    assert second["content_imported"] == 1
    assert with_protection.get_indexed_content(source) == secret
    assert len(with_protection.events(1000)) == event_count
    again = with_protection.merge_from_database(legacy_db)
    assert again["status"] == "already_imported"
    with_protection.close()



def test_archive_plaintext_migration_never_returns_rows_after_protection_failure(tmp_path):
    database = tmp_path / "failed-migration.sqlite3"
    source = _write(tmp_path, "old.txt", b"old source")
    secret = "MUST_STAY_HIDDEN_IF_COMPACTION_FAILS"

    initial = lai.ArchiveIndex(database, content_protector=_TEST_PROTECTOR)
    initial.index_file(source)
    with initial._connection:
        initial._connection.execute(
            """
            INSERT INTO archive_content
                (path, content_text, content_search, content_sha256, extracted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(source.resolve()), secret, secret.casefold(),
                hashlib.sha256(secret.encode("utf-8")).hexdigest(),
                "2026-12-15T00:00:00+00:00",
            ),
        )
    initial.close()

    class BrokenAfterProbeProtector:
        def __init__(self):
            self.protect_calls = 0

        def protect(self, value: bytes) -> bytes:
            self.protect_calls += 1
            if self.protect_calls == 1:
                return _TEST_PROTECTOR.protect(value)
            raise OSError("protection unavailable during migration")

        def unprotect(self, value: bytes) -> bytes:
            return _TEST_PROTECTOR.unprotect(value)

    reopened = lai.ArchiveIndex(database, content_protector=BrokenAfterProbeProtector())
    assert reopened.content_protection_available is False
    assert reopened.has_unprotected_persistent_content is True
    assert reopened.get_indexed_content(source) is None
    assert reopened.list_items(query="MUST_STAY_HIDDEN") == []
    reopened.close()


def test_merge_from_database_never_imports_content_for_a_newer_target_revision(tmp_path):
    source_file = _write(tmp_path, "docs/revision.txt", b"legacy revision")
    legacy_db = tmp_path / "legacy.sqlite3"
    legacy = lai.ArchiveIndex(legacy_db, content_protector=_TEST_PROTECTOR)
    legacy.index_file(source_file)
    legacy.index_content(source_file, "legacy content that must not be used")
    legacy.close()

    destination = lai.ArchiveIndex(content_protector=_TEST_PROTECTOR)
    destination.index_file(source_file)
    source_file.write_bytes(b"newer source bytes")
    destination.index_file(source_file)
    result = destination.merge_from_database(legacy_db)
    assert result["status"] == "merged"
    assert result["content_imported"] == 0
    assert destination.get_indexed_content(source_file) is None
    destination.close()


def test_merge_from_database_preserves_unrecognized_source_schema(tmp_path):
    source_db = tmp_path / "unrelated.sqlite3"
    connection = sqlite3.connect(source_db)
    connection.execute("CREATE TABLE unrelated_data(value TEXT)")
    connection.execute("INSERT INTO unrelated_data(value) VALUES ('keep me')")
    connection.commit()
    connection.close()

    destination = lai.ArchiveIndex()
    result = destination.merge_from_database(source_db)
    assert result["status"] == "source_schema_unrecognized"
    assert source_db.is_file()
    check = sqlite3.connect(source_db)
    try:
        assert check.execute("SELECT value FROM unrelated_data").fetchone()[0] == "keep me"
    finally:
        check.close()
    destination.close()
