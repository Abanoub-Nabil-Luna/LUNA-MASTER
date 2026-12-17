"""luna_port_range — نطاقات المنافذ: تحليل وتحقق وتقاطع.

صيغ مثل 80,443 و1000-2000. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MIN_PORT = 1
MAX_PORT = 65535


def is_valid_port(number):
    "هل المنفذ في المدى الصالح؟"
    try:
        return MIN_PORT <= int(number) <= MAX_PORT
    except (TypeError, ValueError):
        return False


def parse_spec(spec):
    "يحلل وصف نطاقات: 80,443,1000-2000 إلى قائمة (بداية، نهاية)."
    spec = str(spec or "").strip()
    if not spec:
        raise ValueError("empty port spec")
    ranges = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start_s, _, end_s = part.partition("-")
            start, end = int(start_s), int(end_s)
        else:
            start = end = int(part)
        if not (MIN_PORT <= start <= end <= MAX_PORT):
            raise ValueError("bad port range: " + part)
        ranges.append((start, end))
    return merge_ranges(ranges)


def merge_ranges(ranges):
    "يدمج النطاقات المتداخلة أو المتلاصقة."
    if not ranges:
        return []
    ordered = sorted((int(a), int(b)) for a, b in ranges)
    merged = [ordered[0]]
    for start, end in ordered[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end + 1:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def ranges_total(ranges):
    "عدد المنافذ داخل النطاقات."
    return sum(end - start + 1 for start, end in ranges)


def contains(ranges, port):
    "هل المنفذ داخل النطاقات؟"
    port = int(port)
    return any(start <= port <= end for start, end in ranges)


def intersect(a, b):
    "تقاطع قائمتي نطاقات."
    out = []
    for a_start, a_end in a:
        for b_start, b_end in b:
            start = max(a_start, b_start)
            end = min(a_end, b_end)
            if start <= end:
                out.append((start, end))
    return merge_ranges(out)


def subtract(a, b):
    "طرح النطاقات b من a."
    result = list(a)
    for b_start, b_end in b:
        nxt = []
        for a_start, a_end in result:
            if a_end < b_start or a_start > b_end:
                nxt.append((a_start, a_end))
                continue
            if a_start < b_start:
                nxt.append((a_start, b_start - 1))
            if a_end > b_end:
                nxt.append((b_end + 1, a_end))
        result = nxt
    return merge_ranges(result)


def to_spec(ranges):
    "يصيغ النطاقات إلى نص مختصر."
    parts = []
    for start, end in ranges:
        if start == end:
            parts.append(str(start))
        else:
            parts.append(str(start) + "-" + str(end))
    return ",".join(parts)


def well_known(port):
    "تصنيف منفذ معروف شائع."
    known = {
        21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp",
        53: "dns", 80: "http", 110: "pop3", 143: "imap",
        443: "https", 465: "smtps", 587: "submission",
        993: "imaps", 995: "pop3s", 3306: "mysql",
        5432: "postgres", 6379: "redis", 8080: "http-alt",
    }
    return known.get(int(port))


__all__ = [
    "MIN_PORT", "MAX_PORT", "is_valid_port", "parse_spec", "merge_ranges",
    "ranges_total", "contains", "intersect", "subtract", "to_spec",
    "well_known",
]
