"""luna_fasting_window — نافذة الصيام.

حساب نوافذ الصيام المتقطع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PROTOCOLS = {
    "16_8": {"fast": 16, "eat": 8},
    "14_10": {"fast": 14, "eat": 10},
    "18_6": {"fast": 18, "eat": 6},
}


def protocol_hours(protocol):
        "ساعات البروتوكول."
        if protocol not in PROTOCOLS:
                raise KeyError("unknown protocol")
        return dict(PROTOCOLS[protocol])


def validate_protocol(fast, eat):
        "التحقق من صحة البروتوكول."
        fast = int(fast)
        eat = int(eat)
        if fast <= 0 or eat <= 0:
                raise ValueError("hours must be positive")
        if fast + eat != 24:
                raise ValueError("must sum to 24")
        return True


def fasting_start(eat_start_hour, protocol):
        "ساعة بدء الصيام."
        info = protocol_hours(protocol)
        eat_start_hour = int(eat_start_hour)
        if not 0 <= eat_start_hour < 24:
                raise ValueError("hour must be 0..23")
        start = (eat_start_hour + info["eat"]) % 24
        return start


def hours_fasted(start_hour, now_hour):
        "ساعات الصيام المنقضية."
        start_hour = int(start_hour)
        now_hour = int(now_hour)
        if not (0 <= start_hour < 24 and 0 <= now_hour < 24):
                raise ValueError("hours must be 0..23")
        return (now_hour - start_hour) % 24


def protocol_progress(start_hour, now_hour, protocol):
        "تقدم الصيام."
        info = protocol_hours(protocol)
        fasted = hours_fasted(start_hour, now_hour)
        return {
            "fasted": fasted,
            "pct": round(min(fasted / info["fast"] * 100.0, 100.0), 1),
            "done": fasted >= info["fast"],
        }


__all__ = [
    "PROTOCOLS", "protocol_hours", "validate_protocol",
    "fasting_start", "hours_fasted", "protocol_progress",
]
