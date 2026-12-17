# -*- coding: utf-8 -*-
"""اختبارات نموذج تخطيط النوافذ — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_window_layout_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_window_layout_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rects_in_bounds(rects, w, h):
    return all(r.x >= mod.MARGIN and r.y >= mod.MARGIN
               and r.x + r.w <= w - mod.MARGIN and r.y + r.h <= h - mod.MARGIN
               for r in rects)


def no_overlap(rects):
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h:
                return False
    return True


def test_grid_four_panels_no_overlap_in_bounds(mod):
    rects = mod.compute_layout(["أ", "ب", "ج", "د"], 1366, 768, layout="grid", columns=2)
    assert len(rects) == 4
    assert no_overlap(rects) and rects_in_bounds(rects, 1366, 768)
    assert rects[0].x == mod.MARGIN and rects[1].x > rects[0].x + rects[0].w


def test_grid_single_column_is_stack_like(mod):
    rects = mod.compute_layout(["أ", "ب"], 1366, 768, layout="grid", columns=1)
    assert rects[0].y < rects[1].y and rects[0].x == rects[1].x


def test_grid_overflow_rejected(mod):
    with pytest.raises(mod.LayoutError):
        mod.compute_layout([f"ن{i}" for i in range(20)], 800, 600, layout="grid", columns=1)


def test_grid_tiny_screen_rejected(mod):
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ", "ب"], 200, 200, layout="grid", columns=2)


def test_side_layout_geometry(mod):
    rects = mod.compute_layout(["main", "top", "bottom"], 1366, 768, layout="side", sidebar_width=280)
    assert rects[0].w == 1366 - 280 - 3 * mod.MARGIN
    assert rects[1].x == rects[2].x
    assert rects[1].y + rects[1].h + mod.GAP == rects[2].y
    assert no_overlap(rects) and rects_in_bounds(rects, 1366, 768)


def test_side_requires_exactly_three(mod):
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ", "ب"], 1366, 768, layout="side")
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ", "ب", "ج", "د"], 1366, 768, layout="side")


def test_side_sidebar_validation(mod):
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ", "ب", "ج"], 1366, 768, layout="side", sidebar_width=100)
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ", "ب", "ج"], 1366, 768, layout="side", sidebar_width=900)


def test_stack_equal_rows(mod):
    rects = mod.compute_layout(["أ", "ب", "ج"], 1024, 600, layout="stack")
    heights = {r.h for r in rects}
    assert len(heights) == 1
    assert no_overlap(rects) and rects_in_bounds(rects, 1024, 600)


def test_validation_matrix(mod):
    with pytest.raises(mod.LayoutError):
        mod.compute_layout([], 1366, 768)
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["", "ب"], 1366, 768)
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ", "أ"], 1366, 768)
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ"], 100, 768)
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ"], 1366, 768, layout="diagonal")
    with pytest.raises(mod.LayoutError):
        mod.compute_layout(["أ"], 1366, 768, layout="grid", columns=9)


def test_dict_shape(mod):
    rect = mod.compute_layout(["لوحة"], 1366, 768, layout="grid", columns=1)[0]
    assert set(rect.to_dict()) == {"title", "x", "y", "w", "h"}
