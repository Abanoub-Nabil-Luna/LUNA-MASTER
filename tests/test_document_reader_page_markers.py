from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
FOUNDATION = CORE / "core_foundation"
for candidate in (str(ROOT), str(CORE), str(FOUNDATION)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from lok_capabilities import DocumentReader  # noqa: E402


def test_pdf_reader_preserves_physical_page_numbers(monkeypatch, tmp_path):
    class FakePage:
        def __init__(self, text: str):
            self._text = text

        def extract_text(self):
            return self._text

    class FakePdfReader:
        def __init__(self, _path, strict=False):
            self.pages = [
                FakePage("مقدمة التقرير"),
                FakePage(""),
                FakePage("النتائج والتوصيات"),
            ]

    monkeypatch.setitem(
        sys.modules,
        "pypdf",
        SimpleNamespace(PdfReader=FakePdfReader),
    )
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"%PDF test fixture")

    extracted = DocumentReader._read_pdf(pdf)

    assert "[صفحة 1]\nمقدمة التقرير" in extracted
    assert "[صفحة 3]\nالنتائج والتوصيات" in extracted
    assert "[صفحة 2]" not in extracted
    assert "\\n" not in extracted.replace("\n", "")
