"""luna_yoga_flow — تدفق اليوغا.

سلاسل وضع وزمن الجلسة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

POSES = {
    "mountain": 30,
    "down_dog": 45,
    "warrior": 60,
    "tree": 40,
    "child": 90,
    "cobra": 30,
    "cat_cow": 45,
}


def flow_sequence(names):
        "التحقق من سلسلة أوضاع وإرجاعها."
        if not names:
                raise ValueError("empty flow")
        for name in names:
                if name not in POSES:
                        raise KeyError("unknown pose: " + str(name))
        return list(names)


def flow_seconds(names):
        "زمن التدفق بالثواني."
        flow_sequence(names)
        return sum(POSES[name] for name in names)


def rounds_time(names, rounds):
        "زمن الجلسة بعدد الدورات."
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        return flow_seconds(names) * rounds


def balance_poses(names):
        "الأوضاع التي تحمل ثقلًا على قدم واحدة."
        flow_sequence(names)
        return [name for name in names if name in ("tree", "warrior")]


def rest_ratio(names, rest_seconds=10):
        "نسبة الراحة إلى الأداء في التدفق."
        active = flow_seconds(names)
        rest = float(rest_seconds) * (len(names) - 1)
        if rest < 0:
                rest = 0.0
        if active == 0:
                return 0.0
        return round(rest / active, 2)


__all__ = [
    "POSES", "flow_sequence", "flow_seconds",
    "rounds_time", "balance_poses", "rest_ratio",
]
