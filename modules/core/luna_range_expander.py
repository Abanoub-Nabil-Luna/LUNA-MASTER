"""luna_range_expander — توسيع أوصاف المدى إلى قوائم.

صيغ 1-5 و8 وخطوات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def expand_spec(spec, step=1, max_items=10000):
    "يوسّع وصفًا مثل 1-5,8,10-20:2 إلى قائمة."
    step = int(step)
    if step <= 0:
        raise ValueError("step must be positive")
    spec = str(spec or "").strip()
    if not spec:
        raise ValueError("empty spec")
    out = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        pieces = part.split(":")
        if len(pieces) > 2:
            raise ValueError("bad part: " + part)
        body = pieces[0]
        part_step = int(pieces[1]) if len(pieces) == 2 else 1
        if part_step <= 0:
            raise ValueError("bad step in: " + part)
        if "-" in body:
            start_s, _, end_s = body.partition("-")
            start, end = int(start_s), int(end_s)
            if end < start:
                raise ValueError("reversed range: " + body)
            for value in range(start, end + 1, part_step):
                out.append(value)
        else:
            if part_step != 1:
                raise ValueError("step needs a range: " + part)
            out.append(int(body))
        if len(out) > max_items:
            raise ValueError("spec too large")
    return out


def compress(values):
    "يضغط قائمة مرتبة إلى وصف مدى."
    if not values:
        return ""
    ordered = sorted(set(int(v) for v in values))
    parts = []
    start = prev = ordered[0]
    for value in ordered[1:]:
        if value == prev + 1:
            prev = value
            continue
        parts.append(_range_text(start, prev))
        start = prev = value
    parts.append(_range_text(start, prev))
    return ",".join(parts)


def _range_text(start, end):
    "نص مدى داخلي."
    if start == end:
        return str(start)
    return str(start) + "-" + str(end)


def missing_in(values, start=None, end=None):
    "الفجوات داخل مدى القيم."
    ordered = sorted(set(int(v) for v in values))
    if not ordered:
        return []
    low = start if start is not None else ordered[0]
    high = end if end is not None else ordered[-1]
    present = set(ordered)
    out = []
    for value in range(low, high + 1):
        if value not in present:
            out.append(value)
    return out


def overlaps(a_spec, b_spec):
    "هل يلتقي مديان في أي نقطة؟"
    set_a = set(expand_spec(a_spec))
    set_b = set(expand_spec(b_spec))
    return bool(set_a & set_b)


def intersection(a_spec, b_spec):
    "نقاط التقاطع كقائمة."
    return sorted(set(expand_spec(a_spec)) & set(expand_spec(b_spec)))


def chunks_of_range(start, end, size):
    "يقسم مدى إلى شرائح بحجم ثابت."
    start, end, size = int(start), int(end), int(size)
    if size <= 0:
        raise ValueError("size must be positive")
    if end < start:
        raise ValueError("end before start")
    out = []
    for chunk_start in range(start, end + 1, size):
        out.append((chunk_start, min(chunk_start + size - 1, end)))
    return out


def padded_values(values, width):
    "ينسق قيمًا بأصفار بادئة بعرض ثابت."
    width = int(width)
    if width <= 0:
        raise ValueError("width must be positive")
    return [str(int(v)).zfill(width) for v in values]


__all__ = [
    "expand_spec", "compress", "missing_in", "overlaps", "intersection",
    "chunks_of_range", "padded_values",
]
