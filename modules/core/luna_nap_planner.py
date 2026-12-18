"""luna_nap_planner — مخطط القيلولة.

أطوال قيلولة ووقت مثالي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

NAP_TYPES = {
    "power": 20,
    "recovery": 45,
    "full_cycle": 90,
}


def nap_length(nap_type):
        "طول القيلولة بالدقائق."
        if nap_type not in NAP_TYPES:
                raise KeyError("unknown nap type")
        return NAP_TYPES[nap_type]


def wake_time(start_minutes, nap_type):
        "وقت الاستيقاظ (من منتصف الليل بالدقائق)."
        start_minutes = float(start_minutes)
        if start_minutes < 0:
                raise ValueError("negative start")
        return int(round(start_minutes + nap_length(nap_type))) % 1440


def nap_window(now_minutes):
        "هل الوقت مناسب للقيلولة (13:00-16:00)؟"
        now_minutes = float(now_minutes)
        if now_minutes < 0:
                raise ValueError("negative minutes")
        clock = now_minutes % 1440
        return 13 * 60 <= clock <= 16 * 60


def caffeine_cutoff(now_minutes, sleep_minutes):
        "دقائق حتى موعد آخر كافيين (6 ساعات قبل النوم)."
        now_minutes = float(now_minutes)
        sleep_minutes = float(sleep_minutes)
        if now_minutes < 0 or sleep_minutes < 0:
                raise ValueError("negative minutes")
        cutoff = (sleep_minutes - 360) % 1440
        return int(round((cutoff - now_minutes) % 1440))


def grogginess_risk(nap_minutes):
        "خطر الخمول بعد الاستيقاظ."
        nap_minutes = int(nap_minutes)
        if nap_minutes < 0:
                raise ValueError("negative minutes")
        if nap_minutes <= 20:
            return "low"
        if nap_minutes < 60:
            return "high"
        return "medium"


__all__ = [
    "NAP_TYPES", "nap_length", "wake_time",
    "nap_window", "caffeine_cutoff", "grogginess_risk",
]
