"""luna_list_chunk — تقطيع القوائم ودورانها وتقسيمها.

أجزاء ثابتة ومتساوية وشرائح ذكية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def chunk(items, size):
    "أجزاء متتالية بحجم ثابت."
    size = int(size)
    if size <= 0:
        raise ValueError("size must be positive")
    items = list(items)
    return [items[i:i + size] for i in range(0, len(items), size)]


def chunk_exact(items, parts):
    "يقسم إلى n أجزاء متساوية تقريبًا."
    parts = int(parts)
    if parts <= 0:
        raise ValueError("parts must be positive")
    items = list(items)
    if not items:
        return [[] for _ in range(parts)]
    size = -(-len(items) // parts)
    return chunk(items, size)[:parts] + [[] for _ in range(max(0, parts - len(chunk(items, size))))]


def window(items, size, step=1):
    "نوافذ منزلقة."
    size = int(size)
    step = int(step)
    if size <= 0 or step <= 0:
        raise ValueError("size and step must be positive")
    items = list(items)
    return [items[i:i + size] for i in range(0, max(0, len(items) - size + 1), step)]


def pairwise(items):
    "أزواج متتالية."
    return window(items, 2, 1)


def rotate(items, shift):
    "يدور القائمة يمينًا بمقدار موجب."
    items = list(items)
    size = len(items)
    if size == 0:
        return []
    shift = int(shift) % size
    return items[-shift:] + items[:-shift] if shift else items


def interleave(*lists):
    "يتخلل قوائمًا عنصرًا بعنصر."
    out = []
    iterators = [iter(lst) for lst in lists]
    while iterators:
        next_round = []
        for it in iterators:
            value = next(it, None)
            if value is not None:
                out.append(value)
                next_round.append(it)
        iterators = next_round
    return out


def split_at(items, index):
    "يقسم عند فهرس: (قبل، بعد)."
    items = list(items)
    index = int(index)
    if index < 0 or index > len(items):
        raise ValueError("bad index")
    return items[:index], items[index:]


def take(items, count):
    "أول count عناصر."
    count = int(count)
    if count < 0:
        raise ValueError("count must be >= 0")
    return list(items)[:count]


def drop(items, count):
    "يتخطى أول count عناصر."
    count = int(count)
    if count < 0:
        raise ValueError("count must be >= 0")
    return list(items)[count:]


def take_while(items, predicate):
    "يأخذ ما دام الشرط صحيحًا."
    out = []
    for item in items:
        if not predicate(item):
            break
        out.append(item)
    return out


def drop_while(items, predicate):
    "يتخطى ما دام الشرط صحيحًا."
    started = False
    out = []
    for item in items:
        if not started and predicate(item):
            continue
        started = True
        out.append(item)
    return out


def flatten_one_level(lists):
    "يسطّح مستوى واحدًا."
    out = []
    for item in lists:
        if isinstance(item, (list, tuple)):
            out.extend(item)
        else:
            out.append(item)
    return out


def batch_process(items, size, processor):
    "يطبق دالة على كل جزء ويرجع النتائج."
    return [processor(part) for part in chunk(items, size)]


__all__ = [
    "chunk", "chunk_exact", "window", "pairwise", "rotate", "interleave",
    "split_at", "take", "drop", "take_while", "drop_while",
    "flatten_one_level", "batch_process",
]
