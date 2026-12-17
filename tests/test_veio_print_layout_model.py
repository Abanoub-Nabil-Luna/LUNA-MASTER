# -*- coding: utf-8 -*-
"""اختبارات نموذج تخطيط الطباعة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_print_layout_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_print_layout_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_paper_dimensions(mod):
    layout = mod.PrintLayoutModel("a4", "portrait", 15)
    assert layout.paper.width == 210
    assert layout.paper.height == 297
    wide = mod.PrintLayoutModel("a4", "landscape", 15)
    assert wide.paper.width == 297
    assert wide.paper.height == 210


def test_printable_area_math(mod):
    layout = mod.PrintLayoutModel("a4", "portrait", 15)
    area = layout.printable_area(header_lines=1, footer_lines=1, line_height_mm=5)
    assert area["width"] == 180
    assert area["height"] == 297 - 30 - 10


def test_pagination_counts(mod):
    layout = mod.PrintLayoutModel("a4", "portrait", 15)
    report = layout.paginate(100, line_height_mm=5)
    per_page = report["per_page"]
    assert report["pages"] == (100 + per_page - 1) // per_page
    assert report["per_page"] == (297 - 30 - 10) // 5


def test_empty_content_zero_pages(mod):
    layout = mod.PrintLayoutModel()
    report = layout.paginate(0)
    assert report["pages"] == 0
    assert report["utilization_pct"] == 0.0


def test_small_margin_warning(mod):
    layout = mod.PrintLayoutModel("a4", "portrait", 5)
    assert any("هامش صغير" in w for w in layout.warnings())
    report = layout.paginate(10)
    assert any("هامش صغير" in w for w in report["warnings"])


def test_many_pages_warning(mod):
    layout = mod.PrintLayoutModel()
    report = layout.paginate(100000)
    assert any("كبير" in w for w in report["warnings"])
    assert report["pages"] > mod.MAX_PAGES


def test_init_validation(mod):
    for bad_paper in ("b7", "", None, 42):
        with pytest.raises(mod.LayoutError):
            mod.PrintLayoutModel(paper=bad_paper)
    for bad_orient in ("diagonal", "", None):
        with pytest.raises(mod.LayoutError):
            mod.PrintLayoutModel(orientation=bad_orient)
    for bad_margin in (-1, 51, True, "عشرة", 1.5):
        with pytest.raises(mod.LayoutError):
            mod.PrintLayoutModel(margin_mm=bad_margin)


def test_printable_area_validation(mod):
    layout = mod.PrintLayoutModel()
    for bad in (-1, True, "سطر"):
        with pytest.raises(mod.LayoutError):
            layout.printable_area(header_lines=bad)
        with pytest.raises(mod.LayoutError):
            layout.printable_area(footer_lines=bad)
    for bad_height in (1, 21, True, None):
        with pytest.raises(mod.LayoutError):
            layout.printable_area(line_height_mm=bad_height)


def test_margin_wider_than_paper(mod):
    layout = mod.PrintLayoutModel("a5", "portrait", 100)
    with pytest.raises(mod.LayoutError):
        layout.printable_area()


def test_clear_warnings_restores_margin_note(mod):
    layout = mod.PrintLayoutModel("a4", "portrait", 5)
    assert layout.warnings()
    layout.clear_warnings()
    assert len(layout.warnings()) == 1  # الهامش الصغير يبقى منطقيًا


def test_report_paper_shape(mod):
    layout = mod.PrintLayoutModel("letter", "landscape")
    report = layout.paginate(10)
    assert report["paper"]["kind"] == "letter"
    assert report["paper"]["orientation"] == "landscape"
