"""luna_weighted_random — اختيار عشوائي موزون ببذرة قابلة للتكرار.

عجلة حظ، ترجيح تراكمي، وعينات بلا إرجاع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import random as _random


def validate_weights(items, weights):
    "يتحقق من تطابق الأطوال وضوح الأوزان."
    if len(items) != len(weights):
        raise ValueError("items and weights length mismatch")
    if not items:
        raise ValueError("empty items")
    total = 0.0
    for w in weights:
        w = float(w)
        if w < 0:
            raise ValueError("weights cannot be negative")
        total += w
    if total <= 0:
        raise ValueError("total weight must be positive")
    return total


def weighted_choice(items, weights, rng=None):
    "اختيار عنصر واحد موزون."
    validate_weights(items, weights)
    r = rng or _random.random
    ticket = r() * sum(float(w) for w in weights)
    cumulative = 0.0
    for item, w in zip(items, weights):
        cumulative += float(w)
        if ticket < cumulative:
            return item
    return items[-1]


def weighted_sample(items, weights, k, seed=None):
    "عينة بلا إرجاع بترجيح (إزالة تدريجية)."
    validate_weights(items, weights)
    k = int(k)
    if k > len(items):
        raise ValueError("k exceeds items count")
    if k < 0:
        raise ValueError("k must be >= 0")
    rng = _random.Random(seed)
    pool = list(items)
    pool_w = [float(w) for w in weights]
    out = []
    for _ in range(k):
        chosen = weighted_choice(pool, pool_w, rng.random)
        index = pool.index(chosen)
        out.append(chosen)
        pool.pop(index)
        pool_w.pop(index)
        if not pool:
            break
    return out


def cumulative_weights(weights):
    "الأوزان التراكمية المطبعة (0..1)."
    total = sum(float(w) for w in weights)
    if total <= 0:
        raise ValueError("total weight must be positive")
    out = []
    running = 0.0
    for w in weights:
        running += float(w)
        out.append(round(running / total, 6))
    out[-1] = 1.0
    return out


def distribution(items, weights, trials=10000, seed=42):
    "يقيس التوزيع التجريبي للاختيار الموزون."
    rng = _random.Random(seed)
    counts = {item: 0 for item in items}
    for _ in range(trials):
        picked = weighted_choice(items, weights, rng.random)
        counts[picked] += 1
    return {item: round(c / trials, 4) for item, c in counts.items()}


def weighted_shuffle(items, weights, seed=None):
    "ترتيب عشوائي موزون (فرز بمفتاح أسّي)."
    validate_weights(items, weights)
    rng = _random.Random(seed)
    keyed = []
    for item, w in zip(items, weights):
        w = float(w)
        key = rng.random() ** (1.0 / w) if w > 0 else -1.0
        keyed.append((key, item))
    keyed.sort(key=lambda pair: -pair[0])
    return [item for _key, item in keyed]


def seeded_shuffle(items, seed):
    "خلط عادي مثبت البذرة."
    data = list(items)
    _random.Random(seed).shuffle(data)
    return data


def pick_with_probabilities(specs, rng=None):
    "يختار من قائمة أزواج (عنصر، احتمال) مجموعها 1."
    items = [s[0] for s in specs]
    probs = [float(s[1]) for s in specs]
    total = sum(probs)
    if abs(total - 1.0) > 1e-6:
        raise ValueError("probabilities must sum to 1")
    return weighted_choice(items, probs, rng or _random.random)


__all__ = [
    "validate_weights", "weighted_choice", "weighted_sample",
    "cumulative_weights", "distribution", "weighted_shuffle",
    "seeded_shuffle", "pick_with_probabilities",
]
