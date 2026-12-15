from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from modules.services.json_store import load_json, save_json


def test_load_json_does_not_follow_symlinked_file(tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text('{"outside": true}', encoding="utf-8")
    link = tmp_path / "linked.json"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    assert load_json(link, {"default": True}) == {"default": True}


def test_save_json_refuses_symlinked_file_without_changing_target(tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text('{"keep": true}', encoding="utf-8")
    link = tmp_path / "linked.json"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    with pytest.raises(OSError, match="redirected"):
        save_json(link, {"overwrite": True})
    assert json.loads(outside.read_text(encoding="utf-8")) == {"keep": True}


def test_load_and_save_json_refuse_symlinked_parent_directory(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    linked_parent = tmp_path / "linked-parent"
    try:
        linked_parent.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")
    target = linked_parent / "memory.json"
    assert load_json(target, {"safe": True}) == {"safe": True}
    with pytest.raises(OSError, match="redirected"):
        save_json(target, {"unsafe": True})
    assert not (outside / "memory.json").exists()


def test_load_json_backs_up_invalid_json_but_not_unreadable_data(tmp_path, monkeypatch):
    target = tmp_path / "memory.json"
    target.write_text("{broken", encoding="utf-8")
    assert load_json(target, {}) == {}
    backups = list(tmp_path.glob("memory.json.corrupt-*"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == "{broken"


def test_concurrent_json_saves_always_leave_a_complete_document(tmp_path):
    target = tmp_path / "memory.json"

    def write(index):
        save_json(target, {"index": index, "values": list(range(100))})

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write, range(32)))

    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["index"] in range(32)
    assert data["values"] == list(range(100))



def test_load_json_does_not_rename_file_on_permission_error(tmp_path, monkeypatch):
    target = tmp_path / "memory.json"
    target.write_text('{"keep": true}', encoding="utf-8")
    original_open = Path.open

    def denied_open(path, *args, **kwargs):
        if path == target:
            raise PermissionError("permission denied")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", denied_open)
    assert load_json(target, {"default": True}) == {"default": True}
    assert target.exists()
    with original_open(target, "r", encoding="utf-8") as stream:
        assert json.load(stream) == {"keep": True}
    assert not list(tmp_path.glob("memory.json.corrupt-*"))
