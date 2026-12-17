"""luna_climbing_stairs — درج الصعود.

عدّاد طرق الصعود بخطوات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def climb_stairs(steps, allowed=(1, 2)):
        "عدد الطرق لصعود سلّم بخطوات مسموحة."
        steps = int(steps)
        allowed = tuple(sorted({int(a) for a in allowed if int(a) > 0}))
        if steps < 0 or not allowed:
                return 0
        table = [1] + [0] * steps
        for level in range(1, steps + 1):
                table[level] = sum(table[level - step] for step in allowed if step <= level)
        return table[steps]


def climb_stairs_min_cost(cost):
        "أقل تكلفة للوصول للقمة بخطوة أو خطوتين."
        cost = [int(c) for c in cost]
        size = len(cost)
        if size == 0:
                return 0
        if size == 1:
                return cost[0]
        prev2 = cost[0]
        prev1 = cost[1]
        for index in range(2, size):
                current = min(prev2, prev1) + cost[index]
                prev2, prev1 = prev1, current
        return min(prev2, prev1)


def climb_ways_paths(steps, allowed=(1, 2), limit=50):
        "أول طرق الصعود كسلاسل خطوات."
        steps = int(steps)
        allowed = sorted({int(a) for a in allowed if int(a) > 0})
        paths = []

        def walk(remaining, trail):
                if len(paths) >= limit:
                        return
                if remaining == 0:
                        paths.append(list(trail))
                        return
                if remaining < 0:
                        return
                for step in allowed:
                        trail.append(step)
                        walk(remaining - step, trail)
                        trail.pop()

        walk(steps, [])
        return paths


def tribonacci_steps(steps):
        "طرق الصعود بثلاث خطوات 1/2/3."
        return climb_stairs(steps, allowed=(1, 2, 3))


__all__ = [
        "climb_stairs", "climb_stairs_min_cost",
        "climb_ways_paths", "tribonacci_steps",
]
