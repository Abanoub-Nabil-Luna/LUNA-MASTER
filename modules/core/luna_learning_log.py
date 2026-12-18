"""luna_learning_log — سجل التعلم.

تتبع جلسات التعلم اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DAILY_GOAL_MIN = 30


def log_session(log, topic, minutes):
        "تسجيل جلسة."
        if not isinstance(log, dict):
                raise ValueError("log must be dict")
        minutes = int(minutes)
        if minutes <= 0:
                raise ValueError("minutes must be positive")
        if not topic:
                raise ValueError("topic required")
        log[topic] = log.get(topic, 0) + minutes
        return log[topic]


def total_minutes(log):
        "مجموع الدقائق."
        if not isinstance(log, dict):
                raise ValueError("log must be dict")
        return sum(log.values())


def goal_met(minutes):
        "هل تحقق هدف اليوم؟"
        minutes = int(minutes)
        if minutes < 0:
                raise ValueError("negative minutes")
        return minutes >= DAILY_GOAL_MIN


def top_topics(log, n=3):
        "أكثر المواد تعلمًا."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        ranked = sorted(log.items(), key=lambda pair: (-pair[1], pair[0]))
        return [topic for topic, _ in ranked[:n]]


def balance_score(log):
        "درجة التوازن بين المواد."
        if not isinstance(log, dict) or not log:
                raise ValueError("log must be non-empty dict")
        values = list(log.values())
        total = sum(values)
        if total == 0:
                return 0.0
        ideal = total / len(values) / total
        actuals = [v / total for v in values]
        deviation = sum(abs(a - ideal) for a in actuals)
        return round(max(0.0, 100.0 - deviation * 100.0 / 2), 1)


__all__ = [
    "DAILY_GOAL_MIN", "log_session", "total_minutes",
    "goal_met", "top_topics", "balance_score",
]
