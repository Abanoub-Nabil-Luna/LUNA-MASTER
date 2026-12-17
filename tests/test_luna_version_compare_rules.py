# -*- coding: utf-8 -*-
"""اختبارات قواعد مقارنة الإصدارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_version_compare_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_version_compare_rules", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_numeric_comparison(mod):
    compare = mod.VersionCompareRules.compare
    assert compare("1.2.3", "1.2.4") == -1
    assert compare("2.0.0", "1.9.9") == 1
    assert compare("1.2.3", "1.2.3") == 0


def test_pre_release_smaller_than_stable(mod):
    compare = mod.VersionCompareRules.compare
    assert compare("1.0.0-beta", "1.0.0") == -1
    assert compare("1.0.0", "1.0.0-rc1") == 1


def test_pre_kind_order(mod):
    compare = mod.VersionCompareRules.compare
    assert compare("1.0.0-a1", "1.0.0-b1") == -1
    assert compare("1.0.0-b1", "1.0.0-rc1") == -1


def test_pre_number_order(mod):
    compare = mod.VersionCompareRules.compare
    assert compare("1.0.0-rc1", "1.0.0-rc2") == -1
    assert compare("1.0.0-rc10", "1.0.0-rc9") == 1


def test_parse_validation(mod):
    parse = mod.parse_version
    for bad in ("", "1.2", "1.2.3.4", "١.٢.٣", "1.2.x", "1.2.3-dev",
                "1.2.3-", None, 42, "1.2.3-z9"):
        with pytest.raises(mod.VersionError):
            parse(bad)


def test_parse_strips_whitespace(mod):
    parsed = mod.parse_version("  1.2.3  ")
    assert (parsed.major, parsed.minor, parsed.patch) == (1, 2, 3)


def test_sort_ascending(mod):
    versions = ["1.0.0-rc1", "1.0.0", "0.9.9", "1.0.0-b2"]
    result = mod.VersionCompareRules.sort(versions)
    assert result == ["0.9.9", "1.0.0-b2", "1.0.0-rc1", "1.0.0"]


def test_sort_descending(mod):
    versions = ["1.0.0", "2.0.0", "1.5.0"]
    result = mod.VersionCompareRules.sort(versions, descending=True)
    assert result == ["2.0.0", "1.5.0", "1.0.0"]


def test_sort_validation(mod):
    with pytest.raises(mod.VersionError):
        mod.VersionCompareRules.sort("1.0.0")
    with pytest.raises(mod.VersionError):
        mod.VersionCompareRules.sort(["1.0.0"], descending="نعم")


def test_is_stable(mod):
    check = mod.VersionCompareRules.is_stable
    assert check("1.2.3") is True
    assert check("1.2.3-rc1") is False
    assert check("1.2.3-a") is False


def test_pre_kinds_constant(mod):
    assert mod.PRE_RELEASE_KINDS == {"a": 0, "b": 1, "rc": 2}
