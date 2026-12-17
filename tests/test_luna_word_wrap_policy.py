# -*- coding: utf-8 -*-
"""اختبارات سياسة لف الأسطر — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_word_wrap_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_word_wrap_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def wrap30(mod):
    return mod.WordWrapPolicy(width=30)


def test_simple_wrap_at_word_boundary(wrap30):
    result = wrap30.wrap("أحمد خالد مصطفى محمود سعيد")
    for line in result["lines"]:
        assert len(line) <= 30
    assert result["words"] == 5
    assert result["force_broken"] == 0


def test_all_lines_within_width(wrap30):
    text = "كلمة " * 40
    result = wrap30.wrap(text)
    assert all(len(line) <= 30 for line in result["lines"])
    assert result["words"] == 40


def test_long_word_force_broken(wrap30):
    result = wrap30.wrap("م" * 75)
    assert result["force_broken"] == 2  # 30 + 30 + 15
    assert all(len(line) <= 30 for line in result["lines"])
    assert "".join(result["lines"]) == "م" * 75


def test_empty_lines_preserved(wrap30):
    result = wrap30.wrap("سطر أول\n\nسطر ثالث")
    assert result["lines"] == ["سطر أول", "", "سطر ثالث"]


def test_mixed_content(wrap30):
    result = wrap30.wrap("قصة قصيرة مع كلمةطويلةجداكبيرةفيالنص وأخرى")
    assert all(len(line) <= 30 for line in result["lines"])
    assert result["force_broken"] >= 1


def test_wrap_width_validation(mod):
    for bad in (19, 201, 0, -5, True, "عريض", 40.5):
        with pytest.raises(mod.WrapError):
            mod.WordWrapPolicy(width=bad)
    for good in (20, 200, 80):
        assert mod.WordWrapPolicy(width=good).width == good


def test_non_string_rejected(wrap30, mod):
    for bad in (42, None, ["نص"]):
        with pytest.raises(mod.WrapError):
            wrap30.wrap(bad)


def test_empty_text_single_empty_line(wrap30):
    result = wrap30.wrap("")
    assert result["lines"] == [""]
    assert result["words"] == 0


def test_no_trailing_space_artifacts(wrap30):
    result = wrap30.wrap("كلمات كثيرة جدًا في سطر واحد طويل الحجم")
    assert all(not line.startswith(" ") and not line.endswith(" ")
               for line in result["lines"])
