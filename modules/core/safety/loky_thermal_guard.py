"""Catalog feature: LOKY-059 (الحماية الحرارية).

سياسة حرارية بحالات متدرجة و hysterisis صريح: الحرارة تُقرأ من الخارج
(مستشعرات النظام في الربط لاحقًا)، والمنطق هنا قرارات صادقة قابلة
للاختبار — لا يوقف المحرك بنفسه، يوصي فقط.
"""
from __future__ import annotations

FEATURE_ID = "LOKY-059"
FEATURE_NAME = "الحماية الحرارية"

LEVELS = ("normal", "warm", "hot", "critical")
THRESHOLDS = {"warm": 70.0, "hot": 85.0, "critical": 95.0}
ACTIONS = {
    "normal": [],
    "warm": ["reduce_polling"],
    "hot": ["pause_background_tasks", "reduce_polling"],
    "critical": ["suspend_heavy_work", "notify_user"],
}
HYSTERESIS_READINGS = 2  # تحسّن مستوى الحرارة يتطلب قراءتين متتاليتين


def level_for(temp_c: float) -> str:
    t = float(temp_c)
    if t >= THRESHOLDS["critical"]:
        return "critical"
    if t >= THRESHOLDS["hot"]:
        return "hot"
    if t >= THRESHOLDS["warm"]:
        return "warm"
    return "normal"


class ThermalGuard:
    """تحسّن الحالة يتطلب قراءتين متتاليتين أبرد — كي لا يترجرج المحرك بسرعة."""

    def __init__(self):
        self.current = "normal"
        self._improvement_streak = 0

    def evaluate(self, temp_c) -> dict:
        raw = level_for(temp_c)
        if LEVELS.index(raw) > LEVELS.index(self.current):
            self.current = raw
            self._improvement_streak = 0
        elif raw != self.current:
            self._improvement_streak += 1
            if self._improvement_streak >= HYSTERESIS_READINGS:
                self.current = raw
                self._improvement_streak = 0
        return {
            "status": "ok",
            "feature": FEATURE_ID,
            "temperature_c": round(float(temp_c), 2),
            "level": self.current,
            "recommended_actions": list(ACTIONS[self.current]),
        }


__all__ = ["ACTIONS", "FEATURE_ID", "FEATURE_NAME", "THRESHOLDS", "ThermalGuard", "level_for"]
