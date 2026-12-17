# -*- coding: utf-8 -*-
"""اختبارات عطف القوائم (veio_list_join_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_list_join_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_list_join_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_empty_list(mod):
    assert mod.join_ar([]) == ""


def test_single_item(mod):
    assert mod.join_ar(["تفاح"]) == "تفاح"


def test_two_items(mod):
    assert mod.join_ar(["تفاح", "ب"]) == "تفاح وب"


def test_three_items(mod):
    assert mod.join_ar(["تفاح", "ب", "ج"]) == "تفاح وب وج"


def test_waw_attached_no_space_after(mod):
    result = mod.join_ar(["أ", "ب"])
    assert result.split(" ")[1].startswith("و")


def test_order_preserved(mod):
    result = mod.join_ar(["واحد", "اثنان", "ثلاثة"])
    assert result.index("واحد") < result.index("اثنان") < result.index("ثلاثة")


def test_count_zero(mod):
    assert mod.count_phrase(0, "عنصر", "عناصر") == "لا عناصر"


def test_count_one(mod):
    assert mod.count_phrase(1, "عنصر", "عناصر") == "عنصر"


def test_count_three_to_ten_plural(mod):
    assert mod.count_phrase(3, "عنصر", "عناصر") == "3 عناصر"
    assert mod.count_phrase(10, "عنصر", "عناصر") == "10 عناصر"


def test_count_eleven_plus_singular(mod):
    assert mod.count_phrase(11, "عنصر", "عناصر") == "11 عنصر"
    assert mod.count_phrase(100, "عنصر", "عناصر") == "100 عنصر"


def test_count_two_uses_plural(mod):
    assert mod.count_phrase(2, "عنصر", "عناصر") == "2 عناصر"


def test_reject_non_list(mod):
    with pytest.raises(mod.ListJoinError):
        mod.join_ar("نص")


def test_reject_non_string_item(mod):
    with pytest.raises(mod.ListJoinError):
        mod.join_ar(["أ", 5])


def test_reject_empty_item(mod):
    with pytest.raises(mod.ListJoinError):
        mod.join_ar(["أ", ""])


def test_reject_negative_count(mod):
    with pytest.raises(mod.ListJoinError):
        mod.count_phrase(-1, "عنصر", "عناصر")


def test_reject_bool_count(mod):
    with pytest.raises(mod.ListJoinError):
        mod.count_phrase(True, "عنصر", "عناصر")


def test_reject_empty_words(mod):
    with pytest.raises(mod.ListJoinError):
        mod.count_phrase(3, "", "عناصر")


def test_error_is_value_error(mod):
    assert issubclass(mod.ListJoinError, ValueError)
