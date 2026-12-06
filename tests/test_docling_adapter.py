from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

import lok_capabilities as capabilities
from lok_capabilities import DocumentReader


def test_docling_pdf_requires_preprovisioned_local_models(tmp_path, monkeypatch):
    monkeypatch.setenv("LOKY_DOCUMENT_BACKEND", "docling")
    monkeypatch.delenv("LOKY_DOCLING_ARTIFACTS_PATH", raising=False)

    with pytest.raises(RuntimeError, match="LOKY_DOCLING_ARTIFACTS_PATH"):
        DocumentReader._read_with_docling(tmp_path / "sample.pdf")


def test_docling_pdf_uses_local_models_and_restricts_conversion(tmp_path, monkeypatch):
    artifacts = tmp_path / "models"
    artifacts.mkdir()
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"local test PDF placeholder")
    tesseract = tmp_path / "tesseract.exe"
    tesseract.write_bytes(b"test executable")
    monkeypatch.setenv("LOKY_DOCLING_ARTIFACTS_PATH", str(artifacts))
    monkeypatch.setattr(capabilities.shutil, "which", lambda _name: str(tesseract))

    captured = {}

    class FakePdfPipelineOptions:
        def __init__(self, artifacts_path=None):
            self.artifacts_path = artifacts_path
            self.allow_external_plugins = True
            self.enable_remote_services = True
            self.do_table_structure = False
            self.do_ocr = False
            self.ocr_options = None

    class FakeTesseractCliOcrOptions:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class FakePdfFormatOption:
        def __init__(self, *, pipeline_options):
            self.pipeline_options = pipeline_options

    class FakeDocumentConverter:
        def __init__(self, *, format_options):
            captured["format_options"] = format_options

        def convert(self, source):
            captured["source"] = source
            return types.SimpleNamespace(
                document=types.SimpleNamespace(
                    export_to_markdown=lambda: "# Parsed table\\n| A | B |"
                )
            )

    docling_root = types.ModuleType("docling")
    datamodel = types.ModuleType("docling.datamodel")
    base_models = types.ModuleType("docling.datamodel.base_models")
    base_models.InputFormat = types.SimpleNamespace(PDF="pdf")
    pipeline_options = types.ModuleType("docling.datamodel.pipeline_options")
    pipeline_options.PdfPipelineOptions = FakePdfPipelineOptions
    pipeline_options.TesseractCliOcrOptions = FakeTesseractCliOcrOptions
    converter = types.ModuleType("docling.document_converter")
    converter.DocumentConverter = FakeDocumentConverter
    converter.PdfFormatOption = FakePdfFormatOption
    docling_root.datamodel = datamodel
    datamodel.base_models = base_models
    datamodel.pipeline_options = pipeline_options
    docling_root.document_converter = converter

    monkeypatch.setitem(sys.modules, "docling", docling_root)
    monkeypatch.setitem(sys.modules, "docling.datamodel", datamodel)
    monkeypatch.setitem(sys.modules, "docling.datamodel.base_models", base_models)
    monkeypatch.setitem(sys.modules, "docling.datamodel.pipeline_options", pipeline_options)
    monkeypatch.setitem(sys.modules, "docling.document_converter", converter)

    result = DocumentReader._read_with_docling(pdf, ocr_enabled=True)

    assert result == "# Parsed table\\n| A | B |"
    assert captured["source"] == pdf
    options = captured["format_options"]["pdf"].pipeline_options
    assert options.artifacts_path == str(artifacts)
    assert options.allow_external_plugins is False
    assert options.enable_remote_services is False
    assert options.do_table_structure is True
    assert options.do_ocr is True
    assert options.ocr_options.kwargs == {
        "lang": ["ara", "eng"],
        "tesseract_cmd": str(tesseract),
    }


def test_auto_docling_backend_falls_back_without_local_artifacts(tmp_path, monkeypatch):
    monkeypatch.setenv("LOKY_DOCUMENT_BACKEND", "auto")
    monkeypatch.delenv("LOKY_DOCLING_ARTIFACTS_PATH", raising=False)
    assert DocumentReader._should_use_docling() is False
