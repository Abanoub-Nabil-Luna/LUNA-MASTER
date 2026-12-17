# -*- coding: utf-8 -*-
"""اختبارات بيان الرفع — pytest محلي خالص."""

import pytest

from modules.core.loky_link_upload_manifest import (
    UploadManifest,
    UploadManifestError,
    chunk_count,
    chunk_offsets,
)


def test_chunk_math():
    assert chunk_count(1000, 300) == 4
    assert chunk_count(600, 200) == 3
    assert chunk_count(1024, 1024) == 1
    with pytest.raises(UploadManifestError):
        chunk_count(0, 1024)
    with pytest.raises(UploadManifestError):
        chunk_count(51 * 1024 * 1024, 1024)
    with pytest.raises(UploadManifestError):
        chunk_count(1000, 512)
    with pytest.raises(UploadManifestError):
        chunk_count(1000, 2 * 1024 * 1024)


def test_offsets():
    offs = chunk_offsets(1000, 300)
    assert offs == [0, 300, 600, 900]
    assert chunk_offsets(1024, 1024) == [0]


def test_manifest_flow():
    m = UploadManifest("صورة.png", 600, 200)
    assert m.summary() == {"name": "صورة.png", "chunks": 3, "done": 0,
                           "percent": 0, "complete": False}
    assert m.mark(0) is True
    assert m.mark(0) is True  # مكرر مقبول
    assert m.mark(5) is False
    assert m.percent() == 33
    assert m.missing() == [1, 2]
    m.mark(1)
    m.mark(2)
    assert m.is_complete() is True
    assert m.missing() == []
    assert m.summary()["percent"] == 100


def test_manifest_name_validation():
    with pytest.raises(UploadManifestError):
        UploadManifest("", 600, 200)
    with pytest.raises(UploadManifestError):
        UploadManifest("ط" * 121, 600, 200)
