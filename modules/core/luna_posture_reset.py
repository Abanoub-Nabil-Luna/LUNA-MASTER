"""luna_posture_reset — إعادة ضبط القوام.

تدريبات سريعة للقوام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RESETS = {
    "shoulder_blade_squeeze": 15,
    "chin_tuck": 10,
    "wall_angel": 30,
    "chest_opener": 20,
}


def reset_minutes(resets_done):
        "زمن إعادات الضبط المنجزة."
        if not isinstance(resets_done, (list, tuple)):
                raise TypeError("resets must be a list")
        total = 0
        for reset in resets_done:
                if reset not in RESETS:
                        raise KeyError("unknown reset: " + str(reset))
                total += RESETS[reset]
        return total


def hourly_reset_schedule(work_hours):
        "عدد إعادات الضبط اليومية (كل ساعة عمل)."
        work_hours = float(work_hours)
        if work_hours < 0:
                raise ValueError("negative hours")
        return int(work_hours)


def slump_detector(minutes_since_reset):
        "هل حان وقت إعادة الضبط؟"
        minutes_since_reset = float(minutes_since_reset)
        if minutes_since_reset < 0:
                raise ValueError("negative minutes")
        return minutes_since_reset >= 45


def reset_streak(hourly_log):
        "أطول سلسلة التزام كل ساعة."
        if not hourly_log:
                return 0
        best = 0
        current = 0
        for done in hourly_log:
                if done:
                        current += 1
                        best = max(best, current)
                else:
                        current = 0
        return best


def priority_reset(flags):
        "أولوية إعادة الضبط حسب المشكلة."
        mapping = {
            "forward_head": "chin_tuck",
            "rounded_shoulders": "shoulder_blade_squeeze",
            "tight_chest": "chest_opener",
            "stiff_back": "wall_angel",
        }
        for flag in flags:
                if flag in mapping:
                        return mapping[flag]
        return None


__all__ = [
    "RESETS", "reset_minutes", "hourly_reset_schedule",
    "slump_detector", "reset_streak", "priority_reset",
]
