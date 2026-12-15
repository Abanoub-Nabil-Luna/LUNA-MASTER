from __future__ import annotations

import json
import multiprocessing
import os
import time
from pathlib import Path

import pytest

from modules.foundation.path_safety import path_lock


def _append_under_shared_path_lock(target_text: str, worker: int, barrier) -> None:
    """Spawn-safe worker: read/modify/replace one JSON list under the same path lock."""
    target = Path(target_text)
    barrier.wait(timeout=15)
    for index in range(8):
        with path_lock(target):
            current = json.loads(target.read_text(encoding="utf-8"))
            # Deliberately widen the race window. Without the OS lock, parallel
            # processes read the same snapshot and overwrite one another.
            time.sleep(0.01)
            current.append(f"{worker}:{index}")
            temporary = target.with_name(
                f"{target.name}.{os.getpid()}.{index}.tmp"
            )
            temporary.write_text(
                json.dumps(current, ensure_ascii=False),
                encoding="utf-8",
            )
            os.replace(temporary, target)


def test_path_lock_is_reentrant_for_nested_calls_in_one_thread(tmp_path):
    path = tmp_path / "data.json"
    lock = path_lock(path)
    with lock:
        with path_lock(path):
            with lock:
                assert path_lock(path) is lock


def test_path_lock_serializes_multiple_processes_on_same_file(tmp_path):
    target = tmp_path / "shared.json"
    target.write_text("[]", encoding="utf-8")

    context = multiprocessing.get_context("spawn")
    workers = 4
    barrier = context.Barrier(workers)
    processes = [
        context.Process(
            target=_append_under_shared_path_lock,
            args=(str(target), worker, barrier),
        )
        for worker in range(workers)
    ]

    for process in processes:
        process.start()
    for process in processes:
        process.join(timeout=30)

    alive = [process for process in processes if process.is_alive()]
    for process in alive:
        process.terminate()
        process.join(timeout=5)
    assert not alive, "one or more lock workers hung"
    assert [process.exitcode for process in processes] == [0] * workers

    rows = json.loads(target.read_text(encoding="utf-8"))
    assert len(rows) == workers * 8
    assert len(set(rows)) == workers * 8
    assert {value.split(":", 1)[0] for value in rows} == {
        str(worker) for worker in range(workers)
    }
