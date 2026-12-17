# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لبوابة وضع التركيز."""
import pytest
from datetime import datetime, timedelta, timezone

from modules.core.loky_link_focus_mode import FocusModeGate

NOW = datetime(2025, 6, 10, 14, 0, tzinfo=timezone.utc)


def test_preset_session_window():
    g = FocusModeGate()
    s = g.start("deep", NOW)
    assert s.ends_at == NOW + timedelta(minutes=90)
    assert g.active(NOW + timedelta(minutes=89))
    assert not g.active(NOW + timedelta(minutes=91))
    assert g.minutes_left(NOW + timedelta(minutes=30)) == 60


def test_manual_session_until_stop():
    g = FocusModeGate()
    g.start("manual", NOW)
    assert g.active(NOW + timedelta(hours=5))
    assert g.minutes_left(NOW) is None
    assert g.stop(NOW + timedelta(hours=5)) is True


def test_double_start_rejected():
    g = FocusModeGate()
    g.start("short", NOW)
    with pytest.raises(RuntimeError):
        g.start("short", NOW)


def test_stop_without_session_false():
    g = FocusModeGate()
    assert g.stop(NOW) is False
    g.start("short", NOW)
    assert g.stop(NOW + timedelta(hours=1)) is False  # انتهت أصلًا


def test_unknown_preset_rejected():
    g = FocusModeGate()
    with pytest.raises(ValueError):
        g.start("weekly", NOW)


def test_exceptions_cap_and_bypass():
    g = FocusModeGate(max_pinned_exceptions=1)
    g.start("manual", NOW)
    assert g.add_exception("c1") is True
    assert g.add_exception("c2") is False
    assert g.allow_notification("c1", False, NOW) == "allowed"
    assert g.allow_notification("c9", False, NOW) == "deferred"
    assert g.remove_exception("c1") is True
    assert g.allow_notification("c1", False, NOW) == "deferred"


def test_pinned_exception_only_when_enabled():
    g = FocusModeGate()
    g.start("manual", NOW, allow_pinned=True)
    assert g.allow_notification("cx", True, NOW) == "allowed"
    g.stop(NOW)
    g.start("manual", NOW, allow_pinned=False)
    assert g.allow_notification("cx", True, NOW) == "deferred"


def test_no_session_allows_everything():
    g = FocusModeGate()
    assert g.allow_notification("any", False, NOW) == "allowed"


def test_blank_exception_rejected():
    g = FocusModeGate()
    with pytest.raises(ValueError):
        g.add_exception("  ")
