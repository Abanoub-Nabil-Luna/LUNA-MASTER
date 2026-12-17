"""luna_rest_timer — مؤقت الراحة.

فترات راحة بين التمارين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rest_seconds(intensity):
        "زمن الراحة المقترح حسب الشدة."
        intensity = str(intensity).lower()
        presets = {"light": 45, "moderate": 90, "heavy": 180}
        if intensity not in presets:
                raise ValueError("unknown intensity")
        return presets[intensity]


def interval_breakdown(total_seconds, work, rest):
        "يفكك مدة لدورات عمل/راحة."
        total_seconds = int(total_seconds)
        work = int(work)
        rest = int(rest)
        if total_seconds <= 0 or work <= 0 or rest < 0:
                raise ValueError("bad inputs")
        cycle = work + rest
        full_cycles = total_seconds // cycle
        remainder = total_seconds - full_cycles * cycle
        return {
                "cycles": full_cycles,
                "leftover_work": min(remainder, work),
                "leftover_rest": max(remainder - work, 0),
        }


def next_rest_suggestion(last_rest, felt_tired):
        "يقترح زمن راحة تالٍ."
        last_rest = int(last_rest)
        if last_rest <= 0:
                raise ValueError("bad rest")
        if felt_tired:
                return round(last_rest * 1.25)
        return last_rest


def total_session_time(sets, work, rest):
        "زمن الجلسة الكلي."
        sets = int(sets)
        work = int(work)
        rest = int(rest)
        if sets <= 0 or work <= 0 or rest < 0:
                raise ValueError("bad inputs")
        return sets * work + (sets - 1) * rest


__all__ = [
    "rest_seconds", "interval_breakdown", "next_rest_suggestion", "total_session_time",
]
