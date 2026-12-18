"""luna_posture_score — درجة القوام.

تقييم جودة الجلوس والوقوف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CHECKPOINTS = ["ears", "shoulders", "hips"]


def aligned_count(flags):
        "عدد نقاط المحاذاة الصحيحة."
        if not isinstance(flags, dict):
                raise ValueError("flags must be dict")
        return sum(1 for cp in CHECKPOINTS if flags.get(cp) is True)


def posture_score(flags):
        "درجة القوام من 100."
        if not isinstance(flags, dict):
                raise ValueError("flags must be dict")
        total = len(CHECKPOINTS)
        good = aligned_count(flags)
        return round(good / total * 100.0, 1)


def break_advice(score):
        "نصيحة حسب الدرجة."
        score = float(score)
        if score < 0 or score > 100:
                raise ValueError("score must be 0..100")
        if score >= 100:
                return "keep_going"
        if score >= 66:
                return "minor_fix"
        return "stretch_now"


def sitting_hours_risk(hours):
        "مخاطر الجلوس الطويل."
        hours = float(hours)
        if hours < 0:
                raise ValueError("negative hours")
        if hours <= 4:
            return "low"
        if hours <= 8:
            return "moderate"
        return "high"


def daily_posture_log(entries):
        "سجل يومي للقوام."
        if not isinstance(entries, list):
                raise ValueError("entries must be a list")
        if not entries:
                return {"average": 0.0, "checks": 0}
        scores = [posture_score(e) for e in entries]
        return {
            "average": round(sum(scores) / len(scores), 1),
            "checks": len(scores),
        }


__all__ = [
    "CHECKPOINTS", "aligned_count", "posture_score",
    "break_advice", "sitting_hours_risk", "daily_posture_log",
]
