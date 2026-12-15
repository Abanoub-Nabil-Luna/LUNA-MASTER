from __future__ import annotations

import json
import multiprocessing
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from modules.foundation.path_safety import path_lock
from modules.services.json_store import load_json, save_json



def _append_json_store_entry_under_shared_lock(path_text, worker, barrier):
    target = Path(path_text)
    barrier.wait(timeout=15)
    for index in range(6):
        # The public store helpers take this same lock internally. The outer
        # transaction lock keeps the complete read/modify/write atomic across
        # independent VEIO processes, not just each individual file syscall.
        with path_lock(target):
            rows = load_json(target, [])
            time.sleep(0.01)
            rows.append(f"{worker}:{index}")
            save_json(target, rows)


def test_json_store_helpers_work_inside_cross_process_transactions(tmp_path):
    target = tmp_path / "shared.json"
    target.write_text("[]", encoding="utf-8")

    context = multiprocessing.get_context("spawn")
    workers = 4
    barrier = context.Barrier(workers)
    processes = [
        context.Process(
            target=_append_json_store_entry_under_shared_lock,
            args=(str(target), worker, barrier),
        )
        for worker in range(workers)
    ]

    for process in processes:
        process.start()
    for process in processes:
        process.join(timeout=35)

    alive = [process for process in processes if process.is_alive()]
    for process in alive:
        process.terminate()
        process.join(timeout=5)

    assert not alive, "JSON store worker hung waiting for the shared path lock"
    assert [process.exitcode for process in processes] == [0] * workers

    rows = json.loads(target.read_text(encoding="utf-8"))
    expected = {f"{worker}:{index}" for worker in range(workers) for index in range(6)}
    assert len(rows) == workers * 6
    assert set(rows) == expected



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
