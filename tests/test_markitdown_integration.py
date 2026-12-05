from __future__ import annotations

import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from lok_capabilities import DocumentReader


def test_markitdown_reads_only_allowlisted_local_formats_with_plugins_disabled(tmp_path, monkeypatch):
    source = tmp_path / "notes.epub"
    source.write_bytes(b"local test file")
    calls = {}

    class FakeMarkItDown:
        def __init__(self, *, enable_plugins):
            calls["plugins"] = enable_plugins

        def convert(self, path):
            calls["path"] = path
            return SimpleNamespace(text_content="# Local document\n\nExtracted content")

    fake_module = ModuleType("markitdown")
    fake_module.MarkItDown = FakeMarkItDown
    monkeypatch.setitem(sys.modules, "markitdown", fake_module)

    result = DocumentReader.read(source, ocr_enabled=False)

    assert "Extracted content" in result
    assert calls == {"plugins": False, "path": str(source.resolve())}


def test_markitdown_rejects_archives_urls_and_unknown_extensions_without_loading_plugin(tmp_path, monkeypatch):
    source = tmp_path / "payload.zip"
    source.write_bytes(b"not a real archive")
    fake_module = ModuleType("markitdown")

    class MustNotInitialize:
        def __init__(self, **kwargs):
            pytest.fail("MarkItDown must not be initialized for a rejected extension")

    fake_module.MarkItDown = MustNotInitialize
    monkeypatch.setitem(sys.modules, "markitdown", fake_module)

    with pytest.raises(ValueError, match="غير مدعوم"):
        DocumentReader.read(source, ocr_enabled=False)


def test_markitdown_missing_dependency_has_actionable_message(tmp_path, monkeypatch):
    source = tmp_path / "notes.epub"
    source.write_bytes(b"local test file")
    monkeypatch.setitem(sys.modules, "markitdown", None)

    with pytest.raises(RuntimeError, match="requirements-optional"):
        DocumentReader.read(source, ocr_enabled=False)


def test_markitdown_result_is_bounded_to_document_reader_limit(tmp_path, monkeypatch):
    source = tmp_path / "notes.eml"
    source.write_bytes(b"local test file")

    class FakeMarkItDown:
        def __init__(self, *, enable_plugins):
            assert enable_plugins is False

        def convert(self, _path):
            return SimpleNamespace(text_content="x" * (DocumentReader.MAX_CHARS + 100))

    fake_module = ModuleType("markitdown")
    fake_module.MarkItDown = FakeMarkItDown
    monkeypatch.setitem(sys.modules, "markitdown", fake_module)

    result = DocumentReader.read(source, ocr_enabled=False)
    assert len(result) == DocumentReader.MAX_CHARS
