"""luna_rest_timer — مؤقت الراحة.

إدارة فترات الراحة بين المجموعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

REST_BY_GOAL = {
    "strength": 180,
    "hypertrophy": 90,
    "endurance": 45,
}


def rest_seconds(goal):
        "ثواني الراحة."
        if goal not in REST_BY_GOAL:
                raise KeyError("unknown goal")
        return REST_BY_GOAL[goal]


def total_rest(sets, goal):
        "إجمالي الراحة."
        sets = int(sets)
        if sets < 0:
                raise ValueError("negative sets")
        return max(sets - 1, 0) * rest_seconds(goal)


def session_time(sets, work_sec, goal):
        "زمن الجلسة كاملًا."
        sets = int(sets)
        work_sec = int(work_sec)
        if sets <= 0 or work_sec < 0:
                raise ValueError("bad input")
        return sets * work_sec + total_rest(sets, goal)


def timer_display(seconds):
        "عرض المؤقت."
        seconds = int(seconds)
        if seconds < 0:
                raise ValueError("negative seconds")
        minutes = seconds // 60
        rest = seconds % 60
        return str(minutes) + ":" + str(rest).zfill(2)


def rest_progress(elapsed, goal):
        "تقدم الراحة."
        elapsed = int(elapsed)
        total = rest_seconds(goal)
        if elapsed < 0:
                raise ValueError("negative elapsed")
        return round(min(elapsed / total * 100.0, 100.0), 1)


__all__ = [
    "REST_BY_GOAL", "rest_seconds", "total_rest",
    "session_time", "timer_display", "rest_progress",
]
