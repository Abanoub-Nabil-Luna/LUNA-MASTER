# -*- coding: utf-8 -*-
"""اختبارات pytest النقية للوحة تجاوز السكون."""
import pytest

from modules.core.loky_link_quiet_override import QuietOverrideBoard

H = 3_600_000


def test_outside_quiet_always_notify():
    b = QuietOverrideBoard()
    assert b.should_notify("c1", False, 0) is True


def test_inside_quiet_needs_grant():
    b = QuietOverrideBoard()
    assert b.should_notify("c1", True, 0) is False
    b.grant("c1", 2, 0)
    assert b.should_notify("c1", True, H) is True
    assert b.should_notify("c1", True, 3 * H) is False  # انتهى ونُظّف


def test_grant_respects_max():
    b = QuietOverrideBoard(max_override_hours=8)
    assert b.grant("c1", 9, 0) is None
    assert b.grant("c1", 8, 0) == 8 * H


def test_negative_hours_rejected():
    b = QuietOverrideBoard()
    with pytest.raises(ValueError):
        b.grant("c1", 0, 0)
    with pytest.raises(ValueError):
        b.grant("c1", -2, 0)


def test_revoke_and_status():
    b = QuietOverrideBoard()
    assert b.status_text("c1", 0) == "خاضعة للسكون العام"
    b.grant("c1", 4, 0)
    assert b.status_text("c1", H + 1) == "متجاوزة لمدة 3 ساعة"
    assert b.revoke("c1") is True
    assert b.revoke("c1") is False
    assert b.status_text("c1", 0) == "خاضعة للسكون العام"


def test_active_count_and_prune():
    b = QuietOverrideBoard()
    b.grant("a", 1, 0)
    b.grant("b", 5, 0)
    assert b.active_count(2 * H) == 1
    assert b.prune(2 * H) == 1
    assert b.active_count(2 * H) == 1
    assert b.prune(10 * H) == 1
    assert b.active_count(10 * H) == 0


def test_blank_id_rejected():
    b = QuietOverrideBoard()
    with pytest.raises(ValueError):
        b.grant("  ", 1, 0)


def test_validation():
    with pytest.raises(ValueError):
        QuietOverrideBoard(max_override_hours=0)
    with pytest.raises(ValueError):
        QuietOverrideBoard(max_override_hours=100)
