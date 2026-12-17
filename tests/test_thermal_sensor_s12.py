# -*- coding: utf-8 -*-
"""اختبارات قراءة الحرارة وعقد الأجهزة بلا مستشعرات — نظام #12 (hardware).

البند من سجل التدقيق: «اختبار قراءات المستشعرات والحرارة على أجهزة
Windows فعلية (كثير من الأجهزة لا توفر قراءات المستشعرات والحرارة)».
الاختبار على جهاز فعلي متطلب الجهاز؛ الجزء القابل للتنفيذ عن بُعد
وهو مغطى هنا: عقد الغياب الصادق (normalize → None، evaluate_reading →
sensor_unavailable بلا مستوى وهمي) ومحول القراءة read_temperature
بمزود psutil مزيف — بلا شبكة وبلا psutil حقيقي.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب) —
أوامر التشغيل على Windows بعد الدمج:
    python -m pytest tests/test_thermal_sensor_s12.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for candidate in (str(ROOT), str(CORE)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from loky_thermal_guard import (  # noqa: E402
    ThermalGuard,
    level_for,
    normalize_sensor_reading,
    read_temperature,
)


# ------------------------------------------------------- طباعة القراءة
def test_normalize_accepts_physical_values_and_rejects_garbage():
    assert normalize_sensor_reading(None) is None
    assert normalize_sensor_reading("72.5") == 72.5
    assert normalize_sensor_reading(45) == 45.0
    assert normalize_sensor_reading(float("nan")) is None
    assert normalize_sensor_reading(-999.0) is None  # خارج النطاق الفيزيائي
    assert normalize_sensor_reading(1000.0) is None
    assert normalize_sensor_reading(object()) is None


# -------------------------------------------- عقد الجهاز بلا مستشعرات
def test_evaluate_reading_without_sensor_is_honest_unavailable():
    guard = ThermalGuard()
    result = guard.evaluate_reading(None)
    assert result["status"] == "sensor_unavailable"
    assert result["temperature_c"] is None
    assert result["level"] == "normal"  # آخر مستوى قائم — لا اختراع
    assert result["recommended_actions"] == []


def test_evaluate_reading_keeps_last_level_when_sensor_drops():
    guard = ThermalGuard()
    guard.evaluate_reading(96.0)
    result = guard.evaluate_reading(None)
    assert result["status"] == "sensor_unavailable"
    assert result["level"] == "critical"  # يبقى على آخر مستوى حقيقي
    assert "suspend_heavy_work" in result["recommended_actions"]


def test_evaluate_reading_valid_value_uses_existing_policy():
    guard = ThermalGuard()
    hot = guard.evaluate_reading(88.0)
    assert hot["status"] == "ok" and hot["level"] == "hot"
    cool = guard.evaluate_reading(50.0)
    assert cool["status"] == "ok" and cool["level"] == "hot"  # hysterisis: قراءة تبريد واحدة لا تكفي


def test_hysteresis_requires_two_consecutive_improvements():
    guard = ThermalGuard()
    guard.evaluate_reading(96.0)
    assert guard.evaluate_reading(45.0)["level"] == "critical"
    assert guard.evaluate_reading(45.0)["level"] == "normal"  # القراءة الباردة الثانية
    assert level_for(45.0) == "normal"


# ---------------------------------------------------- محول القراءة
def test_read_temperature_with_injected_provider():
    assert read_temperature(lambda: 55.0) == 55.0
    assert read_temperature(lambda: None) is None
    assert read_temperature(lambda: "ليس رقمًا") is None
    def broken():
        raise RuntimeError('عطل المستشعر')
    assert read_temperature(broken) is None  # الفشل صمت صادق لا استثناء


def test_read_temperature_fake_psutil_picks_worst_case(monkeypatch):
    reading = SimpleNamespace(current=90.0)
    mild = SimpleNamespace(current=65.0)
    fake = SimpleNamespace(sensors_temperatures=lambda: {"acpitz": [mild], "coretemp": [reading]})
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert read_temperature() == 90.0  # أسوأ حالة حرارية


def test_read_temperature_fake_psutil_without_sensors(monkeypatch):
    fake = SimpleNamespace(sensors_temperatures=lambda: {})
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert read_temperature() is None


def test_read_temperature_without_psutil_module(monkeypatch):
    monkeypatch.setitem(sys.modules, "psutil", None)  # ImportError عند الاستيراد
    assert read_temperature() is None

