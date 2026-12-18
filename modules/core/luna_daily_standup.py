"""luna_daily_standup — الاجتماع اليومي.

تنظيم الاجتماع اليومي السريع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PER_MEMBER_MIN = 2


def standup_minutes(members):
        "مدة الاجتماع."
        members = int(members)
        if members <= 0:
                raise ValueError("members must be positive")
        return members * PER_MEMBER_MIN


def overtime(minutes, limit=15):
        "التجاوز عن الحد."
        minutes = int(minutes)
        limit = int(limit)
        if minutes < 0 or limit <= 0:
                raise ValueError("bad input")
        return max(minutes - limit, 0)


def blockers_report(raises):
        "تقرير العوائق."
        if not isinstance(raises, dict):
                raise ValueError("raises must be dict")
        blocked = sorted(name for name, flag in raises.items() if flag)
        return {"blocked": blocked, "count": len(blocked)}


def attendance_pct(present, total):
        "نسبة الحضور."
        present = int(present)
        total = int(total)
        if present < 0 or total <= 0:
                raise ValueError("bad input")
        if present > total:
                raise ValueError("present exceeds total")
        return round(present / total * 100.0, 1)


def standup_quality(minutes, blockers, attendance):
        "تقييم جودة الاجتماع."
        minutes = int(minutes)
        blockers = int(blockers)
        attendance = float(attendance)
        if minutes < 0 or blockers < 0 or not 0 <= attendance <= 100:
                raise ValueError("bad input")
        score = 100.0
        if minutes > 15:
                score -= (minutes - 15) * 2
        score -= blockers * 3
        score -= (100.0 - attendance) * 0.2
        return round(max(score, 0.0), 1)


__all__ = [
    "PER_MEMBER_MIN", "standup_minutes", "overtime",
    "blockers_report", "attendance_pct", "standup_quality",
]
