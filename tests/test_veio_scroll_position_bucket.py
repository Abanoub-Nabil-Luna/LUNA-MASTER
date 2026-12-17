# -*- coding: utf-8 -*-
"""اختبارات سلال التمرير (veio_scroll_position_bucket) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_scroll_position_bucket.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_scroll_position_bucket", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_edges_values(mod):
    assert mod.TOP_EDGE == 0.1
    assert mod.BOTTOM_EDGE == 0.9


def test_top_zero(mod):
    assert mod.scroll_bucket(0.0) == "أعلى"


def test_top_boundary(mod):
    assert mod.scroll_bucket(0.1) == "أعلى"


def test_just_after_top(mod):
    assert mod.scroll_bucket(0.11) == "وسط"


def test_middle(mod):
    assert mod.scroll_bucket(0.5) == "وسط"


def test_bottom_boundary(mod):
    assert mod.scroll_bucket(0.9) == "أسفل"


def test_bottom_one(mod):
    assert mod.scroll_bucket(1.0) == "أسفل"


def test_result_from_labels_only(mod):
    labels = {"أعلى", "وسط", "أسفل"}
    for position in (0.0, 0.05, 0.1, 0.3, 0.5, 0.7, 0.9, 0.95, 1.0):
        assert mod.scroll_bucket(position) in labels


def test_integer_one_is_bottom(mod):
    assert mod.scroll_bucket(1) == "أسفل"


def test_reject_negative(mod):
    with pytest.raises(mod.ScrollBucketError):
        mod.scroll_bucket(-0.1)


def test_reject_over_one(mod):
    with pytest.raises(mod.ScrollBucketError):
        mod.scroll_bucket(1.1)


def test_message_mentions_range(mod):
    with pytest.raises(mod.ScrollBucketError) as excinfo:
        mod.scroll_bucket(2.0)
    assert "0.0" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.ScrollBucketError):
        mod.scroll_bucket(True)


def test_reject_non_number(mod):
    with pytest.raises(mod.ScrollBucketError):
        mod.scroll_bucket("0.5")


def test_error_is_value_error(mod):
    assert issubclass(mod.ScrollBucketError, ValueError)
