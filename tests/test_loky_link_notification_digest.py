# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لمجمّع الإشعارات المؤجلة."""
import pytest
from datetime import datetime, timedelta, timezone

from modules.core.loky_link_notification_digest import NotificationDigester

NOW = datetime(2025, 8, 20, 11, 0, tzinfo=timezone.utc)


def test_add_and_dedupe():
    d = NotificationDigester()
    assert d.add("c1", "m1", NOW, "مرحبا") is True
    assert d.add("c1", "m1", NOW, "مرحبا") is False   # مكرر
    assert d.add("c1", "m2", NOW, "ثانية") is True
    assert d.count() == 2


def test_window_filters_old():
    d = NotificationDigester(window_minutes=15)
    d.add("c1", "old", NOW - timedelta(minutes=30), "قديم")
    d.add("c1", "new", NOW - timedelta(minutes=5), "جديد")
    g = d.grouped(NOW)
    assert len(g) == 1
    assert g[0][1] == 1          # الجديد فقط
    assert g[0][2] == "جديد"


def test_grouped_sorted_and_capped():
    d = NotificationDigester(max_conversations=2)
    d.add("a", "a1", NOW, "س1")
    d.add("a", "a2", NOW, "س2")
    d.add("a", "a3", NOW, "س3")
    d.add("b", "b1", NOW, "س4")
    d.add("c", "c1", NOW, "س5")
    g = d.grouped(NOW)
    assert g[0][0] == "a" and g[0][1] == 3
    assert len(g) == 2
    assert d.dropped_overflow(NOW) == 1


def test_headline_counts():
    d = NotificationDigester()
    assert d.headline(NOW) == "لا جديد"
    d.add("c1", "m1", NOW, "س1")
    d.add("c2", "m2", NOW, "س2")
    assert d.headline(NOW) == "2 رسالة جديدة في 2 محادثة خلال 15 دقيقة"


def test_snippet_cleaning():
    d = NotificationDigester(snippet_cap=15)
    d.add("c", "m", NOW, "نص  بفراغات\nزائدة وطويل جدًا للاقتصاد")
    g = d.grouped(NOW)
    assert len(g[0][2]) <= 15
    assert g[0][2].endswith("…")


def test_flush():
    d = NotificationDigester()
    d.add("c1", "m1", NOW, "س")
    assert d.flush() == 1
    assert d.count() == 0
    assert d.flush() == 0


def test_validation():
    d = NotificationDigester()
    with pytest.raises(ValueError):
        d.add("", "m", NOW, "س")
    with pytest.raises(ValueError):
        d.add("c", " ", NOW, "س")
    with pytest.raises(ValueError):
        NotificationDigester(window_minutes=0)
