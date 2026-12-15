# -*- coding: utf-8 -*-
"""Controller tests for the archive UI using the single gated archive service."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

pytest.importorskip("PySide6.QtWidgets")

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for candidate in (str(ROOT), str(CORE)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from loky_group13 import GroupThirteenServices  # noqa: E402
from modules.ui.archive_center import ArchiveCenterController  # noqa: E402


def _write(tmp_path, name, content: bytes):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def test_archive_center_uses_the_single_group_thirteen_store_and_service_gate(tmp_path):
    service = GroupThirteenServices(tmp_path)
    controller = ArchiveCenterController(service)
    first = _write(tmp_path, "files/lecture-one.pdf", b"same document")
    second = _write(tmp_path, "files/lecture-copy.pdf", b"same document")

    assert controller.add_file(first, tags=["course"])["status"] == "ok"
    assert controller.add_file(second)["status"] == "ok"
    assert [row["name"] for row in controller.list_items("lecture-one")] == ["lecture-one.pdf"]
    assert controller.add_tag(str(first), "important") is True
    assert controller.list_items(tag="important")[0]["name"] == "lecture-one.pdf"
    assert len(controller.duplicates()) == 1
    assert controller.stats()["files"] == 2
    assert (service.data_dir / "archive_index.sqlite3").is_file()
    assert not (tmp_path / "lok_data" / "archive" / "archive.sqlite3").exists()

    service.set_enabled("smart_archive", False)
    with pytest.raises(RuntimeError, match="متوقفة"):
        controller.list_items()
    service.close()


def test_archive_center_removal_and_retention_never_delete_source_files(tmp_path):
    service = GroupThirteenServices(tmp_path)
    controller = ArchiveCenterController(service)
    source = _write(tmp_path, "files/keep-me.txt", b"original bytes")

    controller.set_retention(1)
    assert controller.add_file(source)["status"] == "ok"
    future = datetime.now(timezone.utc) + timedelta(days=2)
    preview = controller.preview_expired(future)
    assert preview["status"] == "preview" and preview["count"] == 1
    assert source.read_bytes() == b"original bytes"

    purged = controller.purge_expired(confirmed=True, now=future)
    assert purged["source_files_deleted"] == 0
    assert source.read_bytes() == b"original bytes"

    controller.add_file(source)
    assert controller.remove_record(str(source)) is True
    assert source.exists()
    service.close()
