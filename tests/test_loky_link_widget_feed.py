# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لبناء حمولة الودجت."""
import pytest

from modules.core.loky_link_widget_feed import WidgetFeedBuilder, WidgetEntry


def test_entry_normalization_capped():
    b = WidgetFeedBuilder(snippet_cap=20)
    e = b.entry("c1", "  عنوان طويل جدًا للاختبار الحقيقي  ", 150, "  نص   بفراغات   زائدة " * 3)
    assert e.title == "عنوان طويل جدًا للاختبار"
    assert len(e.snippet) <= 20
    assert e.unread == 99
    assert "  " not in e.snippet


def test_negative_unread_clamped():
    b = WidgetFeedBuilder()
    e = b.entry("c", "ع", -5, "نص")
    assert e.unread == 0


def test_privacy_mode_hides_everything():
    b = WidgetFeedBuilder()
    e = b.entry("c1", "عنوان", 5, "قصاصة")
    payload = b.build([e], privacy_mode=True)
    assert payload["visible"] is False
    assert payload["entries"] == []
    assert b.badge_text(payload) == ""
    assert b.empty_note(payload) == "الخصوصية تخفي المعاينة"


def test_ranking_by_unread_then_id():
    b = WidgetFeedBuilder(max_entries=2)
    a = b.entry("a", "أ", 1, "ن1")
    z = b.entry("z", "ز", 7, "ن2")
    m = b.entry("m", "م", 7, "ن3")
    payload = b.build([a, z, m], privacy_mode=False)
    ids = [e["conversation_id"] for e in payload["entries"]]
    assert ids == ["m", "z"]
    assert payload["total_unread"] == 15


def test_hide_counts_option():
    b = WidgetFeedBuilder()
    e = b.entry("c1", "عنوان", 5, "قصاصة")
    payload = b.build([e], privacy_mode=False, show_unread_counts=False)
    assert payload["entries"][0]["unread"] == 0
    assert payload["total_unread"] == 0
    assert b.badge_text(payload) == ""


def test_badge_text_cap_and_empty():
    b = WidgetFeedBuilder(unread_cap=99)
    e = b.entry("c1", "عنوان", 120, "قصاصة")
    payload = b.build([e], privacy_mode=False)
    assert b.badge_text(payload) == "99+"
    e0 = b.entry("c2", "عنوان", 0, "قصاصة")
    payload0 = b.build([e0], privacy_mode=False)
    assert b.badge_text(payload0) == ""
    assert b.empty_note(payload0) == "لا جديد اليوم"


def test_blank_conversation_rejected():
    b = WidgetFeedBuilder()
    with pytest.raises(ValueError):
        b.entry("  ", "عنوان", 1, "قصاصة")


def test_constructor_validation():
    with pytest.raises(ValueError):
        WidgetFeedBuilder(max_entries=0)
    with pytest.raises(ValueError):
        WidgetFeedBuilder(snippet_cap=5)
