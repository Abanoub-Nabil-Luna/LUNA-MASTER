# -*- coding: utf-8 -*-
"""اختبارات سياسة ألوان الطرفية — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_terminal_color_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_terminal_color_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def policy(mod):
    return mod.TerminalColorPolicy(enabled=True)


def test_wrap_error_red(policy, mod):
    result = policy.wrap("error", "فشل الاتصال")
    assert result.startswith(mod.ANSI_CODES["error"])
    assert result.endswith(mod.ANSI_RESET)
    assert "فشل الاتصال" in result


def test_all_levels_map(policy, mod):
    for level in mod.LEVELS:
        wrapped = policy.wrap(level, "نص")
        assert wrapped.startswith(mod.ANSI_CODES[level])


def test_disabled_returns_clean_text(mod):
    policy = mod.TerminalColorPolicy(enabled=False)
    assert policy.wrap("error", "نص") == "نص"


def test_toggle_enabled(policy, mod):
    policy.set_enabled(False)
    assert policy.wrap("info", "نص") == "نص"
    policy.set_enabled(True)
    assert policy.wrap("info", "نص").startswith(mod.ANSI_CODES["info"])
    with pytest.raises(mod.ColorError):
        policy.set_enabled("نعم")


def test_strip_ansi_removes_codes(policy, mod):
    dirty = mod.ANSI_CODES["error"] + "نص قديم" + mod.ANSI_RESET
    assert mod.TerminalColorPolicy.strip_ansi(dirty) == "نص قديم"
    assert mod.TerminalColorPolicy.strip_ansi("نص نظيف") == "نص نظيف"


def test_wrap_cleans_nested_codes(policy):
    dirty = "\u001b[31mمزدوج\u001b[0m"
    result = policy.wrap("success", dirty)
    assert "\u001b[31m" not in result.replace("\u001b[32m", "", 1)
    assert result.count("\u001b") == 2  # بداية + إعادة تعيين فقط


def test_wrap_level_validation(policy, mod):
    for bad in ("fatal", "", None, 42):
        with pytest.raises(mod.ColorError):
            policy.wrap(bad, "نص")


def test_wrap_text_validation(policy, mod):
    for bad in (42, None, ["نص"]):
        with pytest.raises(mod.ColorError):
            policy.wrap("info", bad)


def test_strip_ansi_unterminated_stops(mod):
    assert mod.TerminalColorPolicy.strip_ansi("\u001b[31نص") == ""


def test_case_insensitive_level(policy):
    assert policy.wrap("ERROR", "نص").startswith("\u001b[31m")
