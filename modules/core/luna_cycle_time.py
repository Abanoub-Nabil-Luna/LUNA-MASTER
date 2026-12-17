"""luna_cycle_time — زمن الدورة.

قياس أزمنة الإنجاز. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def cycle_time(starts_ends):
        "أزمنة دورة من أزواج (بداية, نهاية)."
        times = []
        for start, end in starts_ends:
                if end < start:
                        raise ValueError("end before start")
                times.append(end - start)
        return times


def average_cycle(times):
        "متوسط زمن الدورة."
        if not times:
                return 0.0
        return round(sum(times) / len(times), 2)


def lead_vs_cycle(lead_times, cycle_times):
        "متوسط فرق الانتظار."
        if len(lead_times) != len(cycle_times):
                raise ValueError("length mismatch")
        if not lead_times:
                return 0.0
        gaps = [l - c for l, c in zip(lead_times, cycle_times)]
        if any(g < 0 for g in gaps):
                raise ValueError("lead less than cycle")
        return round(sum(gaps) / len(gaps), 2)


def percentile_85(times):
        "المئين 85 للتقدير."
        if not times:
                return 0
        ordered = sorted(times)
        index = min(int(0.85 * len(ordered)), len(ordered) - 1)
        return ordered[index]


def throughput_window(completions, window_days):
        "عدد المكتملات في نافذة أيام."
        window_days = int(window_days)
        if window_days <= 0:
                raise ValueError("window must be positive")
        return sum(1 for day in completions if 0 <= day < window_days)


__all__ = [
        "cycle_time", "average_cycle", "lead_vs_cycle",
        "percentile_85", "throughput_window",
]
