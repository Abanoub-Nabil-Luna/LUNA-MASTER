# -*- coding: utf-8 -*-
"""اختبارات مصيّر شريط الحالة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_status_bar_formatter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_status_bar_formatter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def fmt(mod):
    return mod.StatusBarFormatter()


def test_basic_render_with_separator(fmt):
    result = fmt.render([
        {"label": "الاتصال", "value": "متصل"},
        {"label": "الطابور", "value": 3},
    ])
    assert result["text"] == "الاتصال: متصل | الطابور: 3"
    assert result["parts"] == 2
    assert result["truncated"] is False


def test_invisible_and_empty_dropped_with_counts(fmt):
    result = fmt.render([
        {"label": "أ", "value": "1"},
        {"label": "مخفي", "value": "2", "visible": False},
        {"label": "فارغ", "value": "   "},
        {"label": "ب", "value": "2"},
    ])
    assert result["text"] == "أ: 1 | ب: 2"
    assert result["dropped"] == 1
    assert result["parts"] == 2


def test_truncation_with_ellipsis(mod):
    fmt = mod.StatusBarFormatter(max_length=20)
    result = fmt.render([{"label": "نص طويل جدًا هنا", "value": "قيمة ممتدة للطول"}])
    assert result["truncated"] is True
    assert result["text"].endswith("…")
    assert result["length"] <= 20


def test_numeric_values_accepted(fmt):
    result = fmt.render([{"label": "ذاكرة", "value": 512}])
    assert result["text"] == "ذاكرة: 512"


def test_custom_separator(fmt, mod):
    custom = mod.StatusBarFormatter(separator=" · ")
    result = custom.render([
        {"label": "أ", "value": "1"},
        {"label": "ب", "value": "2"},
    ])
    assert result["text"] == "أ: 1 · ب: 2"


def test_non_string_value_rejected(fmt, mod):
    with pytest.raises(mod.StatusError):
        fmt.render([{"label": "خلل", "value": ["قائمة"]}])


def test_render_validation(fmt, mod):
    with pytest.raises(mod.StatusError):
        fmt.render("ليس قائمة")
    with pytest.raises(mod.StatusError):
        fmt.render(["نص مباشر"])
    with pytest.raises(mod.StatusError):
        fmt.render([{"value": "بلا ملصق"}])
    with pytest.raises(mod.StatusError):
        fmt.render([{"label": "س", "value": "1", "visible": "نعم"}])


def test_init_validation(mod):
    for bad_len in (19, 301, True, "عشرون", 40.5):
        with pytest.raises(mod.StatusError):
            mod.StatusBarFormatter(max_length=bad_len)
    for bad_sep in ("", None, 42, "فاصل طويل جدًا"):
        with pytest.raises(mod.StatusError):
            mod.StatusBarFormatter(separator=bad_sep)


def test_empty_segments_render_empty(fmt):
    result = fmt.render([])
    assert result["text"] == ""
    assert result["parts"] == 0
    assert result["truncated"] is False
