# -*- coding: utf-8 -*-
"""اختبارات مجموعة امتداد الملف — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_file_ext_group.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_file_ext_group", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_png_images(mod):
    assert mod.extension_group("photo.png") == "صور"


def test_uppercase_ext(mod):
    assert mod.extension_group("DOC.PDF") == "مستندات"


def test_leading_dot(mod):
    assert mod.extension_group(".png") == "صور"


def test_bare_ext(mod):
    assert mod.extension_group("wav") == "صوت"


def test_full_filename(mod):
    assert mod.extension_group("report.docx") == "مستندات"


def test_markdown_texts(mod):
    assert mod.extension_group("notes.md") == "نصوص"


def test_unknown_other(mod):
    assert mod.extension_group("archive.xyz") == "أخرى"


def test_no_extension_other(mod):
    assert mod.extension_group("ملف_بلا_امتداد") == "أخرى"


def test_empty_other(mod):
    assert mod.extension_group("") == "أخرى"


def test_double_dot_takes_last(mod):
    assert mod.extension_group("my.photo.png") == "صور"


def test_result_known_groups(mod):
    for name in ("a.png", "b.pdf", "c.mp3", "d.txt", "e.zzz"):
        assert mod.extension_group(name) in ("صور", "مستندات", "صوت", "نصوص", "أخرى")


def test_reject_non_str(mod):
    with pytest.raises(mod.FileExtGroupError):
        mod.extension_group(7)


def test_reject_none(mod):
    with pytest.raises(mod.FileExtGroupError):
        mod.extension_group(None)


def test_reject_bool(mod):
    with pytest.raises(mod.FileExtGroupError):
        mod.extension_group(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.FileExtGroupError, ValueError)
