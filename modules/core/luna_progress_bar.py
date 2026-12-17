"""luna_progress_bar — أشرطة تقدم نصية مع تقدير الوقت المتبقي.

قوالب قابلة للتخصيص وألوان ANSI اختيارية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import time as _time


class ProgressBar:
    "شريط تقدم نصي قابل للإعادة."

    def __init__(self, total, width=30, fill="#", empty="-",
                 prefix="تم: ", suffix="", show_eta=False, start_time=None):
        if total <= 0:
            raise ValueError("total must be positive")
        if width <= 0:
            raise ValueError("width must be positive")
        self.total = int(total)
        self.width = int(width)
        self.fill = fill
        self.empty = empty
        self.prefix = prefix
        self.suffix = suffix
        self.show_eta = show_eta
        self._start = start_time if start_time is not None else _time.time()
        self._value = 0

    def update(self, value):
        "يحدّث القيمة الحالية."
        value = int(value)
        if value < 0:
            raise ValueError("value cannot be negative")
        self._value = min(value, self.total)

    def increment(self, step=1):
        "يزيد خطوة."
        self.update(self._value + step)

    @property
    def value(self):
        "القيمة الحالية."
        return self._value

    @property
    def fraction(self):
        "النسبة 0..1."
        return self._value / self.total

    def percent(self):
        "النسبة المئوية."
        return round(self.fraction * 100, 1)

    def elapsed(self, now=None):
        "الزمن المنقضي."
        now = now if now is not None else _time.time()
        return max(0.0, now - self._start)

    def eta(self, now=None):
        "الزمن المتبقي المتوقع بالثواني."
        if self._value == 0:
            return None
        now = now if now is not None else _time.time()
        rate = self.elapsed(now) / self._value
        return rate * (self.total - self._value)

    def format_eta(self, now=None):
        "ETA منسق."
        eta = self.eta(now)
        if eta is None:
            return "؟"
        return _format_duration(eta)

    def render(self, now=None):
        "يرسم الشريط كسلسلة."
        filled = int(self.fraction * self.width)
        bar = self.fill * filled + self.empty * (self.width - filled)
        text = self.prefix + "[" + bar + "] " + str(self.percent()) + "%"
        text += " (" + str(self._value) + "/" + str(self.total) + ")"
        if self.show_eta:
            text += " ETA: " + self.format_eta(now)
        if self.suffix:
            text += " " + self.suffix
        return text

    def reset(self, start_time=None):
        "يعيد الشريط للصفر."
        self._value = 0
        self._start = start_time if start_time is not None else _time.time()


def _format_duration(seconds):
    seconds = int(max(0, seconds))
    if seconds < 60:
        return str(seconds) + "s"
    minutes, sec = divmod(seconds, 60)
    if minutes < 60:
        return str(minutes) + "m" + str(sec).zfill(2) + "s"
    hours, minutes = divmod(minutes, 60)
    return str(hours) + "h" + str(minutes).zfill(2) + "m"


def simple_bar(fraction, width=20, fill="#", empty="-"):
    "شريط مباشر من نسبة 0..1."
    if not 0 <= fraction <= 1:
        raise ValueError("fraction must be in [0, 1]")
    if width <= 0:
        raise ValueError("width must be positive")
    filled = round(fraction * width)
    return fill * filled + empty * (width - filled)


def spinner_frame(index, frames=None):
    "إطار دوّار للانتظار."
    frames = frames or ["|", "/", "-", "\\"]
    if not frames:
        raise ValueError("frames cannot be empty")
    return frames[index % len(frames)]


def format_bytes(n):
    "يقرّب حجمًا بالبايت لوحدة بشرية."
    if n < 0:
        raise ValueError("bytes cannot be negative")
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(n)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return str(n) + " B"
            return "{:.1f}".format(value) + " " + unit
        value /= 1024.0
    return str(n) + " B"


__all__ = [
    "ProgressBar", "simple_bar", "spinner_frame", "format_bytes",
]
