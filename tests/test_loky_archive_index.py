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



def test_merge_from_database_unions_tags_keeps_newer_metadata_and_is_idempotent(tmp_path):
    source_file = _write(tmp_path, "shared/report.txt", b"version one")
    source_db = tmp_path / "legacy" / "archive.sqlite3"
    destination_db = tmp_path / "canonical" / "archive.sqlite3"

    source_index = lai.ArchiveIndex(source_db, retention_days=5)
    source_index.index_file(source_file, tags=["legacy", "shared"])
    source_index.close()

    destination = lai.ArchiveIndex(destination_db)
    destination.index_file(source_file, tags=["canonical"])
    old_digest = destination.get_item(source_file)["sha256"]

    source_file.write_bytes(b"version two is newer")
    updated_source = lai.ArchiveIndex(source_db)
    updated_source.index_file(source_file, tags=["latest"])
    updated_source.close()

    merged = destination.merge_from_database(source_db)
    item = destination.get_item(source_file)
    assert merged["status"] == "merged"
    assert merged["items_imported"] == 1
    assert item["sha256"] != old_digest
    assert set(item["tags"]) == {"canonical", "latest", "legacy", "shared"}
    assert item["expires_at"] is not None
    assert source_db.is_file()

    event_count = len(destination.events(limit=1000))
    repeated = destination.merge_from_database(source_db)
    assert repeated["status"] == "already_imported"
    assert len(destination.events(limit=1000)) == event_count
    assert source_file.read_bytes() == b"version two is newer"
    destination.close()


def test_group_thirteen_reports_unknown_legacy_archive_schema_without_deleting_it(tmp_path):
    import sqlite3
    import sys
    from pathlib import Path

    repo = Path(__file__).resolve().parents[1]
    core = repo / "modules" / "core"
    if str(core) not in sys.path:
        sys.path.insert(0, str(core))
    from loky_group13 import GroupThirteenServices

    legacy_db = tmp_path / "lok_data" / "archive" / "archive.sqlite3"
    legacy_db.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(legacy_db)
    connection.execute("CREATE TABLE unrelated_data(value TEXT)")
    connection.execute("INSERT INTO unrelated_data(value) VALUES ('preserve me')")
    connection.commit()
    connection.close()

    service = GroupThirteenServices(tmp_path)
    try:
        assert service.archive_migration_error == "source_schema_unrecognized"
        assert legacy_db.is_file()
        check = sqlite3.connect(legacy_db)
        try:
            assert check.execute("SELECT value FROM unrelated_data").fetchone()[0] == "preserve me"
        finally:
            check.close()
        assert service.archive_stats()["files"] == 0
    finally:
        service.close()

def test_manual_remove_only_removes_the_index_record(tmp_path):
    source = _write(tmp_path, "manual.txt", b"source")
    index = lai.ArchiveIndex()
    index.index_file(source)
    assert index.remove(source) is True
    assert index.get_item(source) is None
    assert source.read_bytes() == b"source"
    assert index.events()[0]["event_type"] == "index_record_removed"
    index.close()
