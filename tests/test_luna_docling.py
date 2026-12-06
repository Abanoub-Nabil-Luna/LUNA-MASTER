from __future__ import annotations

import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from luna_docling import DoclingConfigurationError, DoclingPDFReader


def _install_fake_docling(monkeypatch, captured):
    root = ModuleType("docling")
    root.__path__ = []
    datamodel = ModuleType("docling.datamodel")
    datamodel.__path__ = []
    base_models = ModuleType("docling.datamodel.base_models")
    base_models.InputFormat = SimpleNamespace(PDF="pdf-format")
    pipeline_options = ModuleType("docling.datamodel.pipeline_options")

    class FakePdfPipelineOptions:
        def __init__(self, **kwargs):
            captured["pipeline_options"] = kwargs

    pipeline_options.PdfPipelineOptions = FakePdfPipelineOptions
    converter_module = ModuleType("docling.document_converter")

    class FakePdfFormatOption:
        def __init__(self, pipeline_options):
            self.pipeline_options = pipeline_options

    class FakeDocument:
        def export_to_markdown(self):
            return "# Extracted\n\n| Column | Value |\n|---|---|\n| A | B |"

    class FakeDocumentConverter:
        def __init__(self, format_options):
            captured["format_options"] = format_options

        def convert(self, file_path):
            captured["file_path"] = file_path
            return SimpleNamespace(document=FakeDocument())

    converter_module.DocumentConverter = FakeDocumentConverter
    converter_module.PdfFormatOption = FakePdfFormatOption
    for name, module in (
        ("docling", root),
        ("docling.datamodel", datamodel),
        ("docling.datamodel.base_models", base_models),
        ("docling.datamodel.pipeline_options", pipeline_options),
        ("docling.document_converter", converter_module),
    ):
        monkeypatch.setitem(sys.modules, name, module)


def test_docling_requires_explicit_backend_local_artifacts_and_offline_flags(
    tmp_path, monkeypatch
):
    artifacts = tmp_path / "models"
    artifacts.mkdir()
    monkeypatch.setenv("DOCLING_ARTIFACTS_PATH", str(artifacts))
    monkeypatch.delenv("VEIO_DOCUMENT_BACKEND", raising=False)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    with pytest.raises(DoclingConfigurationError, match="غير محدد"):
        DoclingPDFReader.configuration()

    monkeypatch.setenv("VEIO_DOCUMENT_BACKEND", "docling")
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    with pytest.raises(DoclingConfigurationError, match="HF_HUB_OFFLINE"):
        DoclingPDFReader.configuration()


def test_docling_pdf_reader_uses_preloaded_artifacts_and_disables_remote_services(
    tmp_path, monkeypatch
):
    artifacts = tmp_path / "models"
    artifacts.mkdir()
    source = tmp_path / "sample.pdf"
    source.write_bytes(b"%PDF-1.4 fake test payload")

    monkeypatch.setenv("VEIO_DOCUMENT_BACKEND", "docling")
    monkeypatch.setenv("DOCLING_ARTIFACTS_PATH", str(artifacts))
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")

    captured = {}
    _install_fake_docling(monkeypatch, captured)
    result = DoclingPDFReader.read_pdf(source)

    assert result.startswith("# Extracted")
    assert "Column" in result
    options = captured["pipeline_options"]
    assert options["do_ocr"] is False
    assert options["do_table_structure"] is True
    assert options["enable_remote_services"] is False
    assert options["artifacts_path"] == str(artifacts.resolve())
    assert captured["file_path"] == str(source.resolve())


def test_docling_configuration_rejects_symlinked_artifact_directory(tmp_path, monkeypatch):
    real = tmp_path / "real-models"
    real.mkdir()
    link = tmp_path / "linked-models"
    try:
        link.symlink_to(real, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this environment.")

    monkeypatch.setenv("VEIO_DOCUMENT_BACKEND", "docling")
    monkeypatch.setenv("DOCLING_ARTIFACTS_PATH", str(link))
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    with pytest.raises(DoclingConfigurationError, match="رابط رمزي"):
        DoclingPDFReader.configuration()


def test_document_reader_uses_docling_only_after_explicit_backend_selection(
    tmp_path, monkeypatch
):
    from lok_capabilities import DocumentReader
    from luna_docling import DoclingPDFReader

    source = tmp_path / "sample.pdf"
    source.write_bytes(b"%PDF-1.4 dispatch-only")
    monkeypatch.setenv("VEIO_DOCUMENT_BACKEND", "docling")
    monkeypatch.setattr(
        DoclingPDFReader,
        "read_pdf",
        classmethod(lambda cls, path, max_chars=120_000: "Docling structured text"),
    )
    result = DocumentReader.read(source, ocr_enabled=False)
    assert result == "Docling structured text"


def test_docling_adapter_rejects_non_pdf_files(tmp_path, monkeypatch):
    source = tmp_path / "notes.txt"
    source.write_text("not a PDF", encoding="utf-8")
    monkeypatch.setenv("VEIO_DOCUMENT_BACKEND", "docling")
    with pytest.raises(ValueError, match="PDF فقط"):
        DoclingPDFReader.read_pdf(source)
