# -*- coding: utf-8 -*-
"""اختبارات بنّاء أسماء التصدير — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_export_filename_builder.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_export_filename_builder", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TS = "2026-12-17T10:30:45"


def test_basic_name_shape(mod):
    name = mod.build_export_name("تقرير الشهر", "pdf", TS)
    assert name == "تقرير الشهر_20261217-103045.pdf"


def test_reserved_chars_replaced(mod):
    name = mod.build_export_name('تقرير: "الشهر" النهائي?', "docx", TS)
    for char in mod.RESERVED_CHARS:
        assert char not in name
    assert name.startswith("تقرير_ _الشهر_ النهائي_".replace("  ", " ")) or ":" not in name


def test_long_title_clipped(mod):
    name = mod.build_export_name("كلمة " * 30, "pdf", TS)
    stem = name.rsplit("_", 1)[0]
    assert len(stem) <= mod.MAX_BASE
    assert not stem.endswith(" ")


def test_extension_validation(mod):
    for good in ("PDF", ".csv", "md", "xlsx"):
        assert mod.build_export_name("عنوان", good, TS).endswith(good.lstrip(".").lower())
    for bad in ("exe", "", "pdf.exe", 42):
        with pytest.raises(mod.ExportNameError):
            mod.build_export_name("عنوان", bad, TS)


def test_timestamp_validation(mod):
    with pytest.raises(mod.ExportNameError):
        mod.build_export_name("عنوان", "pdf", "ليس طابعًا")


def test_title_validation(mod):
    for bad in ("", "   ", 42, None):
        with pytest.raises(mod.ExportNameError):
            mod.build_export_name(bad, "pdf", TS)


def test_dedupe_names_suffixes(mod):
    report = mod.dedupe_names(["a.pdf", "b.pdf", "a.pdf", "a.pdf"])
    assert report["names"] == ["a.pdf", "b.pdf", "a_2.pdf", "a_3.pdf"]
    assert report["renamed"] == 2
    assert report["changes"] == {"a.pdf": "a_2.pdf"}


def test_dedupe_case_insensitive(mod):
    report = mod.dedupe_names(["A.PDF", "a.pdf"])
    assert report["names"][1] == "a_2.pdf"


def test_dedupe_validation(mod):
    with pytest.raises(mod.ExportNameError):
        mod.dedupe_names(["بلا امتداد"])
    with pytest.raises(mod.ExportNameError):
        mod.dedupe_names("ليست قائمة")


def test_slugify_empty_after_clip(mod):
    # عنوان طويل من مسافات ونقاط فقط بعد التقطيع ⇒ رفض
    with pytest.raises(mod.ExportNameError):
        mod.build_export_name(" . " * 100, "pdf", TS)
