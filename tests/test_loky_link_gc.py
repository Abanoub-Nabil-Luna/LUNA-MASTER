# -*- coding: utf-8 -*-
"""اختبارات تجميع القمامة (pytest)."""

import pytest

from modules.core.loky_link_gc import collect_garbage, freed_bytes_estimate


def test_orphan_after_safety_age():
    files = {"f1": 0.0, "f2": 0.0}
    refs = {"f1"}
    out = collect_garbage(files, refs, now=7200.0)
    assert out.deletable == ["f2"]
    assert out.kept == ["f1"]
    assert out.dangling_refs == []


def test_young_orphan_kept():
    out = collect_garbage({"f1": 0.0}, set(), now=100.0)  # أحدث من ساعة
    assert out.deletable == []
    assert out.kept == ["f1"]


def test_dangling_refs_reported():
    out = collect_garbage({"f1": 0.0}, {"f1", "ghost1", "ghost2"}, now=7200.0)
    assert out.dangling_refs == ["ghost1", "ghost2"]
    assert out.deletable == []


def test_zero_age_allows_immediate():
    out = collect_garbage({"f1": 0.0}, set(), now=5.0, min_age_seconds=0.0)
    assert out.deletable == ["f1"]


def test_freed_bytes():
    assert freed_bytes_estimate(["a", "b"], {"a": 100, "b": 50}) == 150
    assert freed_bytes_estimate(["a", "x"], {"a": 100}) == 100  # x مجهول الحجم
    assert freed_bytes_estimate([], {"a": 1}) == 0
    with pytest.raises(ValueError):
        freed_bytes_estimate(["bad"], {"bad": -1})


def test_negative_age_rejected():
    with pytest.raises(ValueError):
        collect_garbage({}, set(), now=0.0, min_age_seconds=-1)


def test_all_referenced_nothing_freed():
    files = {"a": 0.0, "b": 0.0, "c": 0.0}
    out = collect_garbage(files, set(files), now=99999.0)
    assert out.deletable == [] and len(out.kept) == 3
