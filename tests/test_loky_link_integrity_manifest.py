# -*- coding: utf-8 -*-
"""اختبارات بيان السلامة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_integrity_manifest import (
    build_manifest,
    fnv1a64,
    manifest_size,
    verify_manifest,
)


def test_fnv_deterministic():
    d1 = fnv1a64("مرحبًا")
    d2 = fnv1a64("مرحبًا")
    assert d1 == d2
    assert len(d1) == 16
    assert all(c in "0123456789abcdef" for c in d1)
    assert fnv1a64("") == "cbf29ce484222325"  # محايد FNV
    assert fnv1a64("a") != fnv1a64("b")


def test_build_manifest():
    m = build_manifest([("a.txt", "محتوى"), ("b.txt", "آخر")])
    assert m == {"a.txt": fnv1a64("محتوى"), "b.txt": fnv1a64("آخر")}
    assert manifest_size(m) == 2
    with pytest.raises(ValueError):
        build_manifest([("", "x")])
    with pytest.raises(ValueError):
        build_manifest([("a.txt", "1"), ("a.txt", "2")])


def test_verify_ok_and_changes():
    m = build_manifest([("a.txt", "v1"), ("b.txt", "v2")])
    ok, changed = verify_manifest(m, [("a.txt", "v1"), ("b.txt", "v2")])
    assert ok is True and changed == []
    ok2, changed2 = verify_manifest(m, [("a.txt", "معدل"), ("b.txt", "v2")])
    assert ok2 is False and changed2 == ["a.txt"]
    ok3, changed3 = verify_manifest(m, [])  # كل شيء حُذف
    assert ok3 is False and sorted(changed3) == ["a.txt", "b.txt"]
