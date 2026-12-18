"""luna_hiit_timer — مؤقت التدريب المتقطع.

حساب أزمنة جلسات HIIT. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WORK_SEC = 40
REST_SEC = 20


def round_seconds():
        "زمن الجولة."
        return WORK_SEC + REST_SEC


def session_seconds(rounds):
        "زمن الجلسة."
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        return rounds * round_seconds() - REST_SEC


def work_ratio():
        "نسبة العمل."
        return round(WORK_SEC / round_seconds() * 100.0, 1)


def circuits(rounds_per_circuit, total_rounds):
        "عدد الدوائر."
        rounds_per_circuit = int(rounds_per_circuit)
        total_rounds = int(total_rounds)
        if rounds_per_circuit <= 0 or total_rounds <= 0:
                raise ValueError("bad input")
        circuits_count = total_rounds // rounds_per_circuit
        remainder = total_rounds % rounds_per_circuit
        return {"circuits": circuits_count, "leftover": remainder}


def intensity_label(rounds):
        "تصنيف الشدة."
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        total_min = session_seconds(rounds) / 60.0
        if total_min <= 5:
            return "light"
        if total_min <= 15:
            return "moderate"
        return "intense"


__all__ = [
    "WORK_SEC", "REST_SEC", "round_seconds",
    "session_seconds", "work_ratio", "circuits", "intensity_label",
]
