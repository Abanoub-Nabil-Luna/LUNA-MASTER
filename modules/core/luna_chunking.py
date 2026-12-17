"""luna_chunking — تقسيم القوائم والنصوص إلى دفعات وحزم.

تقسيم بمقاس ثابت أو بعدد حزم أو بموازين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def chunk(items, size):
    "يقسم إلى دفعات مقاسها ثابت."
    size = int(size)
    if size <= 0:
        raise ValueError("size must be positive")
    data = list(items)
    return [data[i:i + size] for i in range(0, len(data), size)]


def chunk_exact(items, parts):
    "يقسم إلى عدد حزم متساوية تقريبًا."
    parts = int(parts)
    if parts <= 0:
        raise ValueError("parts must be positive")
    data = list(items)
    n = len(data)
    base = n // parts
    extra = n % parts
    out = []
    index = 0
    for i in range(parts):
        take = base + (1 if i < extra else 0)
        out.append(data[index:index + take])
        index += take
    return out


def chunk_by_weights(items, weights):
    "يقسم حسب أوزان حزم نسبية."
    weights = [float(w) for w in weights]
    if not weights or any(w <= 0 for w in weights):
        raise ValueError("weights must be positive")
    total = sum(weights)
    n = len(items)
    shares = [int(n * w / total) for w in weights]
    remaining = n - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: -(n * weights[i] / total - shares[i]))
    for i in order[:remaining]:
        shares[i] += 1
    out = []
    index = 0
    for share in shares:
        out.append(list(items)[index:index + share])
        index += share
    return out


def chunk_text(text, size, preserve_words=False):
    "يقسم نصًا إلى مقاطع بطول ثابت."
    size = int(size)
    if size <= 0:
        raise ValueError("size must be positive")
    data = str(text or "")
    if not preserve_words:
        return [data[i:i + size] for i in range(0, len(data), size)]
    words = data.split()
    out = []
    current = []
    current_len = 0
    for word in words:
        add = len(word) + (1 if current else 0)
        if current and current_len + add > size:
            out.append(" ".join(current))
            current = [word]
            current_len = len(word)
        else:
            current.append(word)
            current_len += add
    if current:
        out.append(" ".join(current))
    return out


def window(items, size, step=1):
    "نوافذ منزلقة ثابتة."
    size = int(size)
    step = int(step)
    if size <= 0 or step <= 0:
        raise ValueError("size and step must be positive")
    data = list(items)
    return [data[i:i + size] for i in range(0, max(len(data) - size + 1, 0), step)]


def rolling_pairs(items):
    "أزواج متتالية."
    data = list(items)
    return [(data[i], data[i + 1]) for i in range(len(data) - 1)]


def split_at(items, predicate):
    "يقسم عند كل عنصر يحقق الشرط (العنصر يبدأ المقطع الجديد)."
    out = []
    current = []
    for item in items:
        if predicate(item) and current:
            out.append(current)
            current = [item]
        else:
            current.append(item)
    if current:
        out.append(current)
    return out


def interleave(a, b):
    "ينسج قائمتين بالتناوب."
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a):
            out.append(a[i])
        if i < len(b):
            out.append(b[i])
    return out


def batch_iter(items, size):
    "مولّد دفعات للذاكرة الكبيرة."
    data = list(items)
    for i in range(0, len(data), int(size) if int(size) > 0 else 1):
        if int(size) <= 0:
            raise ValueError("size must be positive")
        yield data[i:i + int(size)]


__all__ = [
    "chunk", "chunk_exact", "chunk_by_weights", "chunk_text", "window",
    "rolling_pairs", "split_at", "interleave", "batch_iter",
]
