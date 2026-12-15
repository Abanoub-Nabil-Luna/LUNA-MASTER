from __future__ import annotations

from pathlib import Path

import pytest

from modules.foundation.path_safety import (
    ensure_safe_sqlite_path, has_reparse_component, is_reparse_point, path_lock,
)


def test_path_lock_is_shared_for_the_same_path(tmp_path):
    target = tmp_path / "credentials.bin"
    assert path_lock(target) is path_lock(target)


def test_reparse_guard_detects_a_symlinked_target(tmp_path):
    target = tmp_path / "real.bin"
    target.write_text("safe", encoding="utf-8")
    link = tmp_path / "linked.bin"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    assert is_reparse_point(link)
    assert has_reparse_component(link)


def test_reparse_guard_detects_a_symlinked_ancestor(tmp_path):
    real_parent = tmp_path / "real-parent"
    real_parent.mkdir()
    link_parent = tmp_path / "linked-parent"
    try:
        link_parent.symlink_to(real_parent, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")
    assert has_reparse_component(link_parent / "credentials" / "apps.bin")


def test_missing_path_components_are_not_treated_as_reparse_points(tmp_path):
    assert not has_reparse_component(tmp_path / "new" / "nested" / "store.bin")


def test_parent_traversal_is_rejected_before_path_normalization(tmp_path):
    unsafe = tmp_path / "linked" / ".." / "credentials.bin"
    assert has_reparse_component(unsafe)



def test_path_guard_detects_windows_reparse_attribute(tmp_path, monkeypatch):
    import stat
    from types import SimpleNamespace

    target = tmp_path / "windows-junction"
    real_lstat = Path.lstat

    def fake_lstat(path):
        if path == target:
            return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x0400)
        return real_lstat(path)

    monkeypatch.setattr(Path, "lstat", fake_lstat)
    assert is_reparse_point(target)
    assert has_reparse_component(target)



@pytest.mark.parametrize("suffix", ["-wal", "-shm", "-journal"])
def test_sqlite_store_guard_rejects_redirected_sidecars(tmp_path, suffix):
    database = tmp_path / "tasks.sqlite3"
    sidecar = Path(f"{database}{suffix}")
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"private")
    try:
        sidecar.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    with pytest.raises(OSError, match="redirected SQLite storage path"):
        ensure_safe_sqlite_path(database)


@pytest.mark.parametrize("suffix", ["-wal", "-shm", "-journal"])
def test_sqlite_store_guard_detects_windows_reparse_sidecars(tmp_path, monkeypatch, suffix):
    import stat
    from types import SimpleNamespace

    database = tmp_path / "tasks.sqlite3"
    sidecar = Path(f"{database}{suffix}")
    original_lstat = Path.lstat

    def fake_lstat(path):
        if path == sidecar:
            return SimpleNamespace(st_mode=stat.S_IFREG, st_file_attributes=0x0400)
        return original_lstat(path)

    monkeypatch.setattr(Path, "lstat", fake_lstat)
    with pytest.raises(OSError, match="redirected SQLite storage path"):
        ensure_safe_sqlite_path(database)


def test_sqlite_store_guard_accepts_normal_missing_database_path(tmp_path):
    database = tmp_path / "nested" / "tasks.sqlite3"
    assert ensure_safe_sqlite_path(database) == database
