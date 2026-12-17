"""luna_daily_goals — الأهداف اليومية.

أهداف وأوزان إنجاز. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class GoalList:
        "قائمة أهداف يومية بأوزان."

        def __init__(self, goals):
                if not goals:
                        raise ValueError("need goals")
                self.goals = dict(goals)
                if any(weight <= 0 for weight in self.goals.values()):
                        raise ValueError("weights must be positive")

        def complete(self, goal):
            "يعلن إنجاز هدف."
            if goal not in self.goals:
                    raise KeyError("unknown goal")
            done = getattr(self, "_done", set())
            done.add(goal)
            self._done = done

        def completed_set(self):
            "المُنجز."
            return getattr(self, "_done", set())

        def progress(self):
                "نسبة الإنجاز الموزونة."
                total = sum(self.goals.values())
                done = sum(self.goals[goal] for goal in self.completed_set())
                return round(done * 100 / total, 2)

        def all_done(self):
                "هل اكتمل كل شيء؟"
                return self.completed_set() == set(self.goals)


def score_day(scores, weights):
        "درجة اليوم من درجات وأوزان."
        if set(scores) != set(weights):
                raise ValueError("keys mismatch")
        total_weight = sum(weights.values())
        if total_weight <= 0:
                raise ValueError("bad weights")
        earned = sum(scores[key] * weights[key] for key in scores)
        if any(not 0 <= s <= 100 for s in scores.values()):
                raise ValueError("scores must be 0..100")
        return round(earned / total_weight, 2)


def priority_order(goals):
        "ترتيب الأهداف تنازليًا بالوزن."
        return sorted(goals, key=lambda goal: (-goals[goal], goal))


def focus_top(goals, k):
        "أعلى k أهداف بالوزن."
        k = int(k)
        if k < 0:
                raise ValueError("k must be >= 0")
        return priority_order(goals)[:k]


__all__ = ["GoalList", "score_day", "priority_order", "focus_top"]
