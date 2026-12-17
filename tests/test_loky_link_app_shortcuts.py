# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لمخطط اختصارات التطبيق."""
import pytest

from modules.core.loky_link_app_shortcuts import ACTIONS, AppShortcutsPlanner


def test_defaults_without_usage():
    p = AppShortcutsPlanner()
    s = p.shortcuts()
    assert len(s) == 4
    assert s[0] == ("new_message", "رسالة جديدة")


def test_usage_moves_to_front():
    p = AppShortcutsPlanner()
    p.record_use("scan_doc")
    p.record_use("search")
    s = p.shortcuts()
    assert s[0] == ("search", "بحث")
    assert s[1] == ("scan_doc", "مسح مستند")


def test_cap_four_max():
    p = AppShortcutsPlanner()
    for a in ["voice_note", "scan_doc", "pair_device", "attach_photo", "search"]:
        p.record_use(a)
    s = p.shortcuts()
    assert len(s) == 4
    assert s[0] == ("search", "بحث")


def test_unknown_action_rejected():
    p = AppShortcutsPlanner()
    with pytest.raises(KeyError):
        p.record_use("hack_mainframe")


def test_labels_complete():
    assert len(ACTIONS) == 6
    p = AppShortcutsPlanner()
    assert p.label_of("voice_note") == "رسالة صوتية"
    assert p.label_of("غير موجود") is None


def test_reset_clears_usage():
    p = AppShortcutsPlanner()
    p.record_use("search")
    p.record_use("search")
    assert p.usage_count() == 1
    assert p.reset() == 1
    assert p.usage_count() == 0
    assert p.shortcuts()[0][0] == "new_message"


def test_describe_line():
    p = AppShortcutsPlanner()
    p.record_use("voice_note")
    assert "4 اختصارات" in p.describe()
    assert "أحدثها: رسالة صوتية" in p.describe()


def test_validation():
    with pytest.raises(ValueError):
        AppShortcutsPlanner(max_shortcuts=0)
    with pytest.raises(ValueError):
        AppShortcutsPlanner(max_shortcuts=99)
