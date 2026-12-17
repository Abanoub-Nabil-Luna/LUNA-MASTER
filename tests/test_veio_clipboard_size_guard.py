# -*- coding: utf-8 -*-
"""اختبارات حارس حجم الحافظة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_clipboard_size_guard.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_clipboard_size_guard", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def guard(mod):
    return mod.ClipboardSizeGuard(max_bytes=100, max_items=3)


def test_accept_within_limits(guard):
    decision = guard.check("نص قصير")
    assert decision["action"] == "accept"
    assert decision["bytes"] == len("نص قصير".encode("utf-8"))


def test_reject_empty(guard):
    assert guard.check("")["reason"] == "المحتوى فارغ"
    assert guard.check("   ")["action"] == "accept"  # مسافات محتوى صالح


def test_reject_oversize(guard):
    decision = guard.check("س" * 101)
    assert decision["action"] == "reject"
    assert "يتجاوز" in decision["reason"]
    assert decision["bytes"] == 101


def test_utf8_multibyte_counted(guard):
    # «س» 2 بايت UTF-8 ⇒ 60 محرفًا = 120 بايت > 100
    decision = guard.check("س" * 60)
    assert decision["action"] == "reject"
    assert decision["bytes"] == 120


def test_reject_non_string(guard, mod):
    decision = guard.check(42)
    assert decision["action"] == "reject"
    with pytest.raises(mod.GuardError):
        mod.ClipboardSizeGuard.byte_length(42)


def test_batch_respects_item_limit(guard):
    result = guard.check_batch(["نص"] * 5)
    assert result["accepted"] == 3
    assert result["rejected"] == 2
    assert any("حد العناصر" in r for r in guard.rejections())


def test_batch_mixed(guard):
    result = guard.check_batch(["صالح", "", "س" * 200, "آخر"])
    assert result["accepted"] == 2
    assert result["rejected"] == 2
    assert result["total_bytes"] == len("صالح".encode("utf-8")) + len("آخر".encode("utf-8"))


def test_rejections_log(guard):
    guard.check("")
    guard.check("س" * 150)
    assert len(guard.rejections()) == 2


def test_check_batch_not_list(guard, mod):
    with pytest.raises(mod.GuardError):
        guard.check_batch("نص")


def test_init_validation(mod):
    for bad_bytes in (0, -1, mod.ABS_MAX_BYTES + 1, True, "ميجا"):
        with pytest.raises(mod.GuardError):
            mod.ClipboardSizeGuard(max_bytes=bad_bytes)
    for bad_items in (0, 201, True, "عشرون"):
        with pytest.raises(mod.GuardError):
            mod.ClipboardSizeGuard(max_items=bad_items)


def test_defaults(mod):
    guard = mod.ClipboardSizeGuard()
    assert guard.max_bytes == mod.DEFAULT_MAX_BYTES
    assert guard.max_items == mod.DEFAULT_MAX_ITEMS
