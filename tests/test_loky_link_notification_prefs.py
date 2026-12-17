# -*- coding: utf-8 -*-
"""اختبارات تفضيلات الإشعارات — pytest محلي خالص."""

import pytest

from modules.core.loky_link_notification_prefs import (
    NotificationPrefs,
    NotificationPrefsError,
)


def test_defaults_and_get():
    p = NotificationPrefs()
    d = p.get("new_message")
    assert d == {"enabled": True, "sound": False, "vibrate": True}
    with pytest.raises(NotificationPrefsError):
        p.get("bogus")
    with pytest.raises(NotificationPrefsError):
        p.get("")


def test_set_constrained():
    p = NotificationPrefs()
    assert p.set("new_message", "sound", True) is True
    assert p.get("new_message")["sound"] is True
    assert p.set("new_message", "bogus_key", True) is False
    assert p.set("new_message", "sound", "نعم") is False  # غير منطقي
    with pytest.raises(NotificationPrefsError):
        p.set("ghost", "sound", True)


def test_set_all_and_muted():
    p = NotificationPrefs()
    assert p.set_all("enabled", False) == 4
    muted = p.muted_kinds()
    assert muted is not None and len(muted) == 4
    assert p.set_all("enabled", True) == 4
    assert p.muted_kinds() is None
    assert p.set_all("bogus", True) == 0


def test_reset():
    p = NotificationPrefs()
    p.set("pairing", "vibrate", False)
    p.reset("pairing")
    assert p.get("pairing")["vibrate"] is True
    p.set_all("sound", True)
    p.reset_all()
    assert p.get("sync_failed")["sound"] is False
    with pytest.raises(NotificationPrefsError):
        p.reset("ghost")
