"""luna_time_ago — صياغة «منذ كم» بالعربية.

ثوانٍ إلى وصف إنساني. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MINUTE = 60
HOUR = 3600
DAY = 86400
WEEK = 604800
MONTH = 2592000
YEAR = 31536000


def breakdown(seconds):
    "يفكك الثواني إلى وحدات."
    seconds = int(seconds)
    if seconds < 0:
        raise ValueError("negative seconds")
    units = (("سنة", YEAR), ("شهر", MONTH), ("أسبوع", WEEK),
             ("يوم", DAY), ("ساعة", HOUR), ("دقيقة", MINUTE), ("ثانية", 1))
    parts = []
    for name, size in units:
        if seconds >= size:
            count = seconds // size
            seconds -= count * size
            parts.append((count, name))
    return parts


def time_ago(seconds, depth=2):
    "وصف عربي: ٣ أيام و٤ ساعات."
    parts = breakdown(seconds)[: max(1, int(depth))]
    if not parts:
        return "الآن"
    return " و".join(str(count) + " " + name for count, name in parts) + " مضت"


def time_until(seconds):
    "وصف مستقبلي."
    parts = breakdown(seconds)[: max(1, int(depth := 2))] if False else breakdown(seconds)[:2]
    if not parts:
        return "الآن"
    return "بعد " + " و".join(str(count) + " " + name for count, name in parts)


def compact_ago(seconds):
    "أقصر وحدة فقط: منذ ٣ أيام."
    parts = breakdown(seconds)
    if not parts:
        return "الآن"
    count, name = parts[0]
    return "منذ " + str(count) + " " + name


def rounded_ago(seconds):
    "تقريب لأقرب وحدة مع أرقام عربية."
    parts = breakdown(seconds)
    if not parts:
        return "الآن"
    count, name = parts[0]
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    rendered = "".join(arabic_digits[int(d)] for d in str(count))
    return "منذ " + rendered + " " + name


def granularity_of(seconds):
    "أدق وحدة مناسبة."
    table = (("سنة", YEAR), ("شهر", MONTH), ("أسبوع", WEEK),
             ("يوم", DAY), ("ساعة", HOUR), ("دقيقة", MINUTE), ("ثانية", 1))
    for name, size in table:
        if seconds >= size:
            return name
    return "ثانية"


def humanize_seconds(seconds, style="long"):
    "أنماط صياغة: long/short/compact."
    seconds = int(seconds)
    if seconds < 0:
        raise ValueError("negative seconds")
    if style == "compact":
        return compact_ago(seconds)
    if style == "short":
        parts = breakdown(seconds)[:1]
        if not parts:
            return "0ث"
        return str(parts[0][0]) + parts[0][1][0]
    return time_ago(seconds)


def between_texts(start_ts, end_ts):
    "وصف الفرق بين طابعين (بالثواني)."
    diff = int(end_ts) - int(start_ts)
    if diff < 0:
        return time_until(-diff)
    return compact_ago(diff)


__all__ = [
    "MINUTE", "HOUR", "DAY", "WEEK", "MONTH", "YEAR", "breakdown",
    "time_ago", "time_until", "compact_ago", "rounded_ago",
    "granularity_of", "humanize_seconds", "between_texts",
]
