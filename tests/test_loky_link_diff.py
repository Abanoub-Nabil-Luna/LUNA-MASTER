# -*- coding: utf-8 -*-
"""اختبارات فرق اللقطات (pytest)."""

import pytest

from modules.core.loky_link_diff import Snapshot, change_summary, diff, merge_snapshots


def snap(d: dict[str, tuple[float, str]]) -> Snapshot:
    return Snapshot(d)


def test_added_removed_modified():
    old = snap({"a": (1.0, "h1"), "b": (1.0, "h2"), "c": (1.0, "h3")})
    new = snap({"a": (2.0, "h1"), "b": (1.0, "h9"), "d": (1.0, "h4")})
    d = diff(old, new)
    assert d.added == ("d",)
    assert d.removed == ("c",)
    assert d.modified == ("b",)
    assert not d.empty()


def test_same_timestamp_different_hash_is_modified():
    old = snap({"a": (5.0, "h1")})
    new = snap({"a": (5.0, "h2")})
    assert diff(old, new).modified == ("a",)


def test_timestamp_only_change_not_modified():
    old = snap({"a": (1.0, "h1")})
    new = snap({"a": (9.0, "h1")})
    assert diff(old, new).empty()


def test_empty_diff_summary():
    old = snap({"a": (1.0, "h")})
    assert change_summary(diff(old, old)) == "لا تغييرات"


def test_summary_text():
    old = snap({"a": (1.0, "h1"), "b": (1.0, "h2")})
    new = snap({"a": (2.0, "hX"), "c": (1.0, "h3")})
    s = change_summary(diff(old, new))
    assert "جديد: 1" in s and "محذوف: 1" in s and "مُعدل: 1" in s


def test_merge_takes_newer():
    base = snap({"a": (1.0, "h1"), "b": (5.0, "hB")})
    other = snap({"a": (9.0, "h2"), "c": (1.0, "hC")})
    merged = merge_snapshots(base, other)
    assert merged["a"] == (9.0, "h2")
    assert merged["b"] == (5.0, "hB")
    assert merged["c"] == (1.0, "hC")


def test_validation_errors():
    with pytest.raises(ValueError):
        diff(snap({"": (1.0, "h")}), snap({}))
    with pytest.raises(ValueError):
        snap({"a": (-1.0, "h")}).validate()
    big = snap({str(i): (1.0, "h") for i in range(10_001)})
    with pytest.raises(ValueError):
        big.validate()


def test_empty_snapshots():
    d = diff(snap({}), snap({}))
    assert d.empty()
    assert d.added == () and d.removed == () and d.modified == ()
