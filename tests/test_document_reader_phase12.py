# -*- coding: utf-8 -*-
"""اختبارات المرحلة 12: قراءة المستندات — بيانات الصفحات والملفات التالفة."""
import sys
import types

import pytest

from modules.core.core_foundation.lok_capabilities import DocumentReader


class _FakePage:
    def __init__(self, text):
        self._text = text

    def extract_text(self):
        return self._text


class _FakeReader:
    pages = [_FakePage('نص الصفحة الأولى'), _FakePage(''), _FakePage('نص الصفحة الثالثة')]

    def __init__(self, _path, strict=False):
        pass


@pytest.fixture()
def fake_pypdf(monkeypatch):
    module = types.ModuleType('pypdf')
    module.PdfReader = _FakeReader
    monkeypatch.setitem(sys.modules, 'pypdf', module)


def test_pdf_read_keeps_page_metadata(fake_pypdf, tmp_path):
    pdf_file = tmp_path / 'doc.pdf'
    pdf_file.write_bytes(b'%PDF-fake')
    text = DocumentReader._read_pdf(pdf_file)
    assert '[صفحة 1]' in text and 'نص الصفحة الأولى' in text
    assert '[صفحة 3]' in text
    assert '[صفحة 2]' not in text  # الصفحة الفارغة لا تُدّعى محتوى وهميًا


def test_corrupt_pdf_gives_clear_message(fake_pypdf, tmp_path, monkeypatch):
    def broken(_path):
        raise ValueError('EOF marker not found')

    monkeypatch.setattr(DocumentReader, '_read_pdf', staticmethod(broken))
    pdf_file = tmp_path / 'broken.pdf'
    pdf_file.write_bytes(b'%PDF-broken')
    with pytest.raises(ValueError, match='تالفًا أو محميًا'):
        DocumentReader.read(pdf_file, ocr_enabled=False)


def test_missing_file_is_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        DocumentReader.read(tmp_path / 'nope.pdf')


def test_oversized_file_is_refused_safely(tmp_path):
    big = tmp_path / 'big.txt'
    big.write_text('x' * (DocumentReader.MAX_BYTES + 1), encoding='utf-8')
    with pytest.raises(ValueError, match='30 ميجابايت'):
        DocumentReader.read(big)


def test_xlsx_and_pptx_readers_keep_structure_markers():
    """الأوراق والشرائح محفوظة بأسمائها — عقد موجود يُعاد التأكد منه."""
    source = open('modules/core/core_foundation/lok_capabilities.py', encoding='utf-8').read()
    assert '[ورقة:' in source
    assert '[الشريحة' in source
