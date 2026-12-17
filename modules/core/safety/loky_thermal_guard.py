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


def normalize_sensor_reading(reading) -> float | None:
    """يطبع قراءة مستشعر خارجي: رقم فيزيائي معقول → float، وغياب/فشل → None.

    الأجهزة كثيرة لا توفر قراءات مستشعرات أو حرارة؛ الغياب ليس خطأ
    ولا رقمًا وهميًا — يعاد None صريحًا كي يتخذ المتصل قرارًا صادقًا.
    """
    if reading is None:
        return None
    try:
        value = float(reading)
    except (TypeError, ValueError):
        return None
    if value != value:  # NaN
        return None
    if value < -50.0 or value > 200.0:  # خارج النطاق الفيزيائي المعقول
        return None
    return value


def read_temperature(provider=None) -> float | None:
    """قراءة صادقة من مزود مستشعرات (psutil افتراضيًا) — بلا اختراع أرقام.

    - بلا psutil أو بلا قراءات على الجهاز → None (الحالة الأشيع على
      الأجهزة المكتبية) — لا استثناء ولا قيمة ملفقة.
    - مزود مخصص (دالة) قابل للحقن للاختبارات دون لمس النظام الحي.
    - عند تعدد المستشعرات يُعاد الأعلى: أسوأ حالة حرارية هي المهمة للحماية.
    """
    if provider is None:
        try:
            import psutil  # اختياري
        except ImportError:
            return None
        getter = getattr(psutil, "sensors_temperatures", None)
        if not callable(getter):
            return None
        try:
            mapping = getter()
        except Exception:
            return None
        readings = []
        for entries in (mapping or {}).values():
            for entry in (entries or []):
                value = normalize_sensor_reading(getattr(entry, "current", None))
                if value is not None:
                    readings.append(value)
        if not readings:
            return None
        return max(readings)  # أسوأ حالة حرارية
    try:
        return normalize_sensor_reading(provider())
    except Exception:
        return None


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

    def evaluate_reading(self, reading) -> dict:
        """عقد الجهاز بلا مستشعرات: غياب القراءة ليس خطأ ولا مستوى وهميًا.

        يعيد status=sensor_unavailable مع آخر مستوى قائم وأفعاله،
        والقراءة الصالحة تمر عبر evaluate كما هي — بلا سلوك مزدوج.
        """
        value = normalize_sensor_reading(reading)
        if value is None:
            return {
                "status": "sensor_unavailable",
                "feature": FEATURE_ID,
                "temperature_c": None,
                "level": self.current,
                "recommended_actions": list(ACTIONS[self.current]),
            }
        return self.evaluate(value)


__all__ = [
    "ACTIONS", "FEATURE_ID", "FEATURE_NAME", "THRESHOLDS", "ThermalGuard",
    "level_for", "normalize_sensor_reading", "read_temperature",
]
