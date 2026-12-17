"""luna_random_pick — اختيارات عشوائية موزونة ومثبتة.

بدون مكتبة random نفسها؛ مولّد خطي قابل للبذرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class LinearRandom:
    "مولّد أرقام شبه عشوائية خطي متطابق (LCG)."

    def __init__(self, seed=42):
        seed = int(seed)
        if seed < 0:
            raise ValueError("seed must be >= 0")
        self._state = seed or 1

    def next_int(self, high):
        "عدد صحيح في [0، high)."
        high = int(high)
        if high <= 0:
            raise ValueError("high must be positive")
        self._state = (1103515245 * self._state + 12345) % (1 << 31)
        return self._state % high

    def next_float(self):
        "عدد في [0، 1)."
        return self.next_int(1_000_000) / 1_000_000

    def state(self):
        "الحالة الحالية للاستنساخ."
        return self._state


def pick(rng, items):
    "عنصر واحد عشوائي."
    items = list(items)
    if not items:
        raise ValueError("empty items")
    return items[rng.next_int(len(items))]


def weighted_pick(rng, items, weights):
    "عنصر واحد حسب أوزان."
    items = list(items)
    weights = [float(w) for w in weights]
    if len(items) != len(weights):
        raise ValueError("items/weights length mismatch")
    if not items:
        raise ValueError("empty items")
    if any(w < 0 for w in weights) or sum(weights) <= 0:
        raise ValueError("weights must be positive and sum > 0")
    cumulative = []
    total = 0.0
    for weight in weights:
        total += weight
        cumulative.append(total)
    point = rng.next_float() * total
    for index, bound in enumerate(cumulative):
        if point < bound:
            return items[index]
    return items[-1]


def sample(rng, items, count):
    "عيّنة بلا تكرار."
    items = list(items)
    count = int(count)
    if count < 0 or count > len(items):
        raise ValueError("bad sample size")
    pool = list(items)
    out = []
    for _ in range(count):
        out.append(pool.pop(rng.next_int(len(pool))))
    return out


def shuffle(rng, items):
    "خلط نسخة جديدة."
    items = list(items)
    for i in range(len(items) - 1, 0, -1):
        j = rng.next_int(i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def reproducible_pick(seed, items, count=1):
    "اختيارات متطابقة لبذرة واحدة."
    rng = LinearRandom(seed)
    out = []
    for _ in range(int(count)):
        out.append(pick(rng, items))
    return out


def weighted_summary(items, weights, trials=1000, seed=7):
    "توزيع تجريبي تقريبي للأوزان."
    rng = LinearRandom(seed)
    counts = {item: 0 for item in items}
    for _ in range(int(trials)):
        counts[weighted_pick(rng, items, weights)] += 1
    return {item: count / trials for item, count in counts.items()}


def dice(rng, sides=6):
    "رمي نرد."
    sides = int(sides)
    if sides < 2:
        raise ValueError("sides must be >= 2")
    return rng.next_int(sides) + 1


def coin(rng, heads="H", tails="T"):
    "عملة."
    return heads if rng.next_int(2) == 0 else tails


__all__ = [
    "LinearRandom", "pick", "weighted_pick", "sample", "shuffle",
    "reproducible_pick", "weighted_summary", "dice", "coin",
]
