# -*- coding: utf-8 -*-
"""اختبارات موزع أعمدة الجدول — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_table_column_sizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_table_column_sizer", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_equal_weights_equal_split(mod):
    sizer = mod.TableColumnSizer([{"min_width": 0}, {"min_width": 0}])
    widths = sizer.distribute(100)
    assert widths == [50, 50]


def test_weighted_proportional_exact_total(mod):
    sizer = mod.TableColumnSizer([
        {"min_width": 0, "weight": 3},
        {"min_width": 0, "weight": 1},
    ])
    widths = sizer.distribute(100)
    assert widths == [75, 25]
    assert sum(widths) == 100


def test_min_widths_reserved_first(mod):
    sizer = mod.TableColumnSizer([
        {"min_width": 40, "weight": 1},
        {"min_width": 10, "weight": 1},
    ])
    widths = sizer.distribute(100)
    assert widths[0] >= 40 and widths[1] >= 10
    assert sum(widths) == 100


def test_remainder_goes_to_largest_fraction(mod):
    sizer = mod.TableColumnSizer([
        {"min_width": 0, "weight": 1},
        {"min_width": 0, "weight": 1},
        {"min_width": 0, "weight": 1},
    ])
    widths = sizer.distribute(100)  # 33.33 لكل — أول عمود يأخذ البقية
    assert sum(widths) == 100
    assert max(widths) == 34


def test_tuple_form_accepted(mod):
    sizer = mod.TableColumnSizer([(10, 2), (10, 1), (0,)])
    widths = sizer.distribute(70)
    assert sum(widths) == 70
    assert widths[0] >= 10 and widths[1] >= 10


def test_mins_exceed_total_rejected(mod):
    sizer = mod.TableColumnSizer([{"min_width": 60}, {"min_width": 60}])
    with pytest.raises(mod.SizerError) as exc:
        sizer.distribute(100)
    assert "تتجاوز" in str(exc.value)


def test_distribute_validation(mod):
    sizer = mod.TableColumnSizer([{"min_width": 0}])
    for bad in (0, -10, True, "عريض", 10.5):
        with pytest.raises(mod.SizerError):
            sizer.distribute(bad)


def test_init_validation(mod):
    for bad_columns in ([], 42, ["عمود"], [{"min_width": -1}], [{"weight": 0}],
                        [{"weight": True}], [{"min_width": 1.5}]):
        with pytest.raises(mod.SizerError):
            mod.TableColumnSizer(bad_columns)
    with pytest.raises(mod.SizerError):
        mod.TableColumnSizer([{"min_width": 0}] * (mod.MAX_COLUMNS + 1))


def test_single_column_gets_all(mod):
    sizer = mod.TableColumnSizer([{"min_width": 5, "weight": 1}])
    assert sizer.distribute(123) == [123]


def test_deterministic_repeats(mod):
    sizer = mod.TableColumnSizer([(0, 2), (0, 1), (0, 1)])
    first = sizer.distribute(97)
    second = sizer.distribute(97)
    assert first == second
