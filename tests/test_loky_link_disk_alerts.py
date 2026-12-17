# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لتنبيهات القرص (قراءة محلية فقط)."""
import pytest

from modules.core.loky_link_disk_alerts import DiskAlertManager


def test_used_percent_basic():
    m = DiskAlertManager()
    assert m.used_percent(1000, 250) == 75
    assert m.used_percent(1000, 0) == 100
    assert m.used_percent(1000, 1000) == 0


def test_used_percent_validation():
    m = DiskAlertManager()
    with pytest.raises(ValueError):
        m.used_percent(0, 10)
    with pytest.raises(ValueError):
        m.used_percent(100, 200)
    with pytest.raises(ValueError):
        m.used_percent(100, -1)


def test_levels_increase():
    m = DiskAlertManager(warn_percent=80, critical_percent=92)
    assert m.level_for(10) == "ok"
    assert m.level_for(85) == "warn"
    assert m.level_for(95) == "critical"


def test_alert_escalates_once_then_mutes():
    m = DiskAlertManager()
    a1 = m.evaluate(1000, 100)
    assert a1.level == "warn" and not a1.message.startswith("(مكتوم)")
    a2 = m.evaluate(1000, 90)
    assert a2.level == "warn" and a2.message.startswith("(مكتوم)")
    a3 = m.evaluate(1000, 5)
    assert a3.level == "critical" and not a3.message.startswith("(مكتوم)")


def test_days_left_rounding_and_none():
    m = DiskAlertManager()
    assert m.days_left(1000, 100.0) == 10
    assert m.days_left(1000, 0.0) is None
    assert m.days_left(0, 10.0) == 0


def test_cleanup_prompt_rule():
    m = DiskAlertManager()
    assert m.should_prompt_cleanup(m.evaluate(1000, 5))
    warn_far = m.evaluate(1000, 199, growth_bytes_per_day=1.0)
    assert warn_far.level == "warn" and not m.should_prompt_cleanup(warn_far)


def test_threshold_validation():
    with pytest.raises(ValueError):
        DiskAlertManager(warn_percent=0)
    with pytest.raises(ValueError):
        DiskAlertManager(warn_percent=95, critical_percent=90)
