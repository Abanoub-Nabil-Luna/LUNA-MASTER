# -*- coding: utf-8 -*-
"""Tests for the persistent, metadata-only LOKY-047 archive ledger."""
from __future__ import annotations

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


def _write(tmp_path, name, content: bytes):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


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
    first = lai.ArchiveIndex(database)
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

    reopened = lai.ArchiveIndex(database)
    assert len(reopened.list_items(query="جدار خلوي")) == 1
    assert reopened.stats()["content_indexed_files"] == 1
    assert reopened.remove(source) is True
    assert reopened.get_indexed_content(source) is None
    assert reopened.list_items(query="بلاستيدات") == []
    assert source.read_bytes() == b"source file bytes"
    reopened.close()




def test_archive_content_uses_fts5_when_available_and_literal_fallback_otherwise(tmp_path):
    database = tmp_path / "archive-fts.sqlite3"
    source = _write(tmp_path, "fts-report.txt", b"archive file bytes")
    index = lai.ArchiveIndex(database)
    index.index_file(source)
    index.index_content(source, "the quick brown fox stores a searchable report")

    assert [row["name"] for row in index.list_items(query="quick brown")] == ["fts-report.txt"]
    if index._fts5_available:
        match_rows = index._connection.execute(
            "SELECT path FROM archive_content_fts WHERE archive_content_fts MATCH ?",
            ('"quick brown"',),
        ).fetchall()
        assert [row["path"] for row in match_rows] == [str(source.resolve())]

    # Exercise the fallback even on platforms that support FTS5.
    index._fts5_available = False
    assert [row["name"] for row in index.list_items(query="quick brown")] == ["fts-report.txt"]
    index.close()

    reopened = lai.ArchiveIndex(database)
    assert [row["name"] for row in reopened.list_items(query="searchable report")] == ["fts-report.txt"]
    if reopened._fts5_available:
        assert reopened._connection.execute(
            "SELECT COUNT(*) FROM archive_content_fts WHERE archive_content_fts MATCH ?",
            ('"searchable report"',),
        ).fetchone()[0] == 1
    reopened.remove(source)
    if reopened._fts5_available:
        assert reopened._connection.execute(
            "SELECT COUNT(*) FROM archive_content_fts"
        ).fetchone()[0] == 0
    assert source.read_bytes() == b"archive file bytes"
    reopened.close()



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

    legacy = lai.ArchiveIndex(legacy_db, retention_days=21)
    assert legacy.index_file(source_file, tags=["legacy", "shared"])["status"] == "ok"
    assert legacy.index_content(source_file, "محتوى مستند قديم قابل للبحث")["status"] == "ok"
    legacy.close()

    destination = lai.ArchiveIndex(canonical_db)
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


def test_merge_from_database_never_imports_content_for_a_newer_target_revision(tmp_path):
    source_file = _write(tmp_path, "docs/revision.txt", b"legacy revision")
    legacy_db = tmp_path / "legacy.sqlite3"
    legacy = lai.ArchiveIndex(legacy_db)
    legacy.index_file(source_file)
    legacy.index_content(source_file, "legacy content that must not be used")
    legacy.close()

    destination = lai.ArchiveIndex()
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
