# -*- coding: utf-8 -*-
"""Controller tests for the optional archive center UI."""
from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from loky_archive_index import ArchiveIndex  # noqa: E402
from modules.ui.archive_center import ArchiveCenterController  # noqa: E402


def _write(tmp_path, name, content: bytes):
    path = tmp_path / name
    path.write_bytes(content)
    return path


def test_archive_center_controller_indexes_searches_tags_and_reports_stats(tmp_path):
    index = ArchiveIndex(tmp_path / "archive.sqlite3")
    controller = ArchiveCenterController(index)
    first = _write(tmp_path, "lecture-one.pdf", b"same document")
    second = _write(tmp_path, "lecture-copy.pdf", b"same document")

    assert controller.add_file(first, tags=["course"])["status"] == "ok"
    assert controller.add_file(second)["status"] == "ok"
    assert [row["name"] for row in controller.list_items("lecture-one")] == ["lecture-one.pdf"]
    assert controller.add_tag(str(first), "important") is True
    assert controller.list_items(tag="important")[0]["name"] == "lecture-one.pdf"
    assert len(controller.duplicates()) == 1
    assert controller.stats()["files"] == 2
    controller.index.close()


def test_archive_center_removal_and_retention_never_delete_source_files(tmp_path):
    index = ArchiveIndex(tmp_path / "archive.sqlite3", retention_days=1)
    controller = ArchiveCenterController(index)
    source = _write(tmp_path, "keep-me.txt", b"original bytes")

    assert controller.add_file(source)["status"] == "ok"
    controller.set_retention(1)
    future = __import__("datetime").datetime.now(__import__("datetime").timezone.utc) + __import__("datetime").timedelta(days=2)
    preview = controller.preview_expired(future)
    assert preview["status"] == "preview" and preview["count"] == 1
    assert source.read_bytes() == b"original bytes"

    purged = controller.purge_expired(confirmed=True, now=future)
    assert purged["source_files_deleted"] == 0
    assert source.read_bytes() == b"original bytes"

    controller.add_file(source)
    assert controller.remove_record(str(source)) is True
    assert source.exists()
    index.close()
