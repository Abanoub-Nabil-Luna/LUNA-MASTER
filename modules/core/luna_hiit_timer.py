"""luna_hiit_timer — مؤقت التدريب المتقطع.

جلسات HIIT وتابوتا وإييموم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def phase_seconds(work_sec, rest_sec, rounds):
        "تسلسل المراحل (راحة بين الجولات فقط)."
        work_sec = int(work_sec)
        rest_sec = int(rest_sec)
        rounds = int(rounds)
        if work_sec <= 0 or rest_sec <= 0:
                raise ValueError("phases must be positive")
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        phases = []
        for i in range(rounds):
                phases.append(work_sec)
                if i < rounds - 1:
                        phases.append(rest_sec)
        return phases


def total_seconds(phases):
        "مجموع الثواني."
        if any(int(sec) < 0 for sec in phases):
                raise ValueError("negative phase")
        return int(sum(int(sec) for sec in phases))


def tabata():
        "بروتوكول تابوتا القياسي."
        return phase_seconds(20, 10, 8)


def emom(rounds):
        "كل دقيقة في الدقيقة: جولة كل 60 ثانية."
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        return [60] * rounds


def cycle_count(minutes, cycle_seconds):
        "عدد الدورات الكاملة في المدة."
        minutes = float(minutes)
        cycle_seconds = float(cycle_seconds)
        if minutes < 0 or cycle_seconds <= 0:
                raise ValueError("invalid values")
        return int((minutes * 60) // cycle_seconds)


__all__ = ["phase_seconds", "total_seconds", "tabata", "emom", "cycle_count"]
