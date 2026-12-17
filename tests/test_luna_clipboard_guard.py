# -*- coding: utf-8 -*-
"""اختبارات حارس الحافظة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_clipboard_guard.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_clipboard_guard", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_plain_text_allows(mod):
    verdict = mod.ClipboardGuard().inspect("نص عادي للنسخ")
    assert verdict.status == "allow" and verdict.reasons == ()


def test_api_key_blocks(mod):
    for secret in ("api_key = sk-123456", "API_KEY: abc123", "password=x", "Bearer abcdefghijklmnop"):
        verdict = mod.ClipboardGuard().inspect(secret)
        assert verdict.status == "block", secret
        assert "سر مكتشف" in verdict.reasons[0]


def test_aws_key_and_pem_block(mod):
    assert mod.ClipboardGuard().inspect("AKIAIOSFODNN7EXAMPLE").status == "block"
    assert mod.ClipboardGuard().inspect("-----BEGIN RSA PRIVATE KEY-----").status == "block"


def test_control_characters_block(mod):
    verdict = mod.ClipboardGuard().inspect("نص\x00مضمن")
    assert verdict.status == "block" and "محارف تحكم" in verdict.reasons[0]
    assert mod.ClipboardGuard().inspect("سطر\nجديد\tتاب").status == "allow"


def test_length_warns_not_blocks(mod):
    guard = mod.ClipboardGuard(max_length=10)
    verdict = guard.inspect("طويل جدًا لحد الحارس")
    assert verdict.status == "warn" and any("أطول من الحد" in r for r in verdict.reasons)


def test_tracking_links_warn(mod):
    verdict = mod.ClipboardGuard().inspect("شوف https://x.com/post?utm_source=tw&id=7")
    assert verdict.status == "warn" and any("تتبع" in r for r in verdict.reasons)


def test_clean_strips_tracking_keeps_rest(mod):
    verdict = mod.ClipboardGuard().inspect(
        "رابط https://x.com/p?utm_source=tw&id=7&fbclid=zz نهاية", clean=True)
    assert "utm_source" not in verdict.cleaned
    assert "fbclid" not in verdict.cleaned
    assert "id=7" in verdict.cleaned
    assert verdict.cleaned.startswith("رابط https://x.com/p?id=7 نهاية")


def test_clean_false_leaves_text_untouched(mod):
    verdict = mod.ClipboardGuard().inspect("  نص   مبعثر  ")
    assert verdict.cleaned == "  نص   مبعثر  "


def test_guard_validation(mod):
    for bad in (0, -1, "عشرة", True):
        with pytest.raises(ValueError):
            mod.ClipboardGuard(max_length=bad)


def test_non_string_rejected(mod):
    with pytest.raises(ValueError):
        mod.ClipboardGuard().inspect(12345)


def test_policy_from_mapping(mod):
    guard = mod.policy_from({"max_length": 50})
    assert guard.inspect("نص قصير").status == "allow"
    with pytest.raises(ValueError):
        mod.policy_from([1, 2])


def test_verdict_dict_shape(mod):
    verdict = mod.ClipboardGuard().inspect("نص")
    assert set(verdict.to_dict()) == {"status", "reasons", "cleaned"}
