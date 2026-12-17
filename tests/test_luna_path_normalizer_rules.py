# -*- coding: utf-8 -*-
"""اختبارات قواعد تطبيع المسارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_path_normalizer_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_path_normalizer_rules", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_backslashes_unified(mod):
    assert mod.PathNormalizerRules.normalize("usr\\local\\bin") == "usr/local/bin"


def test_double_slashes_collapsed(mod):
    assert mod.PathNormalizerRules.normalize("a//b///c") == "a/b/c"


def test_dot_segments_removed(mod):
    assert mod.PathNormalizerRules.normalize("a/./b/./c") == "a/b/c"


def test_dotdot_resolves(mod):
    assert mod.PathNormalizerRules.normalize("a/b/../c") == "a/c"


def test_dotdot_at_absolute_root_ignored(mod):
    assert mod.PathNormalizerRules.normalize("/../../etc/passwd") == "/etc/passwd"


def test_dotdot_relative_preserved(mod):
    assert mod.PathNormalizerRules.normalize("../مجلد") == "../مجلد"
    assert mod.PathNormalizerRules.normalize("a/../../b") == "../b"


def test_absolute_root_preserved(mod):
    assert mod.PathNormalizerRules.normalize("/usr/share") == "/usr/share"


def test_trailing_slash_dropped(mod):
    assert mod.PathNormalizerRules.normalize("a/b/") == "a/b"


def test_empty_after_normalize_rejected(mod):
    for bad in ("", "   ", "/", "./", "..", 42, None):
        with pytest.raises(mod.NormalizeError):
            mod.PathNormalizerRules.normalize(bad)


def test_control_chars_rejected(mod):
    with pytest.raises(mod.NormalizeError):
        mod.PathNormalizerRules.normalize("a\u0001b")


def test_is_absolute(mod):
    check = mod.PathNormalizerRules.is_absolute
    assert check("/usr") is True
    assert check("\\srv") is True
    assert check("usr") is False


def test_join(mod):
    result = mod.PathNormalizerRules.join("base/dir", "./child/../grand")
    assert result == "base/dir/grand"


def test_join_rejects_absolute_part(mod):
    with pytest.raises(mod.NormalizeError):
        mod.PathNormalizerRules.join("base", "/etc")


def test_max_length(mod):
    with pytest.raises(mod.NormalizeError):
        mod.PathNormalizerRules.normalize("a/" + "ب" * 5000)
