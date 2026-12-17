# -*- coding: utf-8 -*-
"""جدول إزاحات المناطق الزمنية (S-ADJ) — تحقق وتحويل حتمي.

عرض الأوقات عبر المناطق يحتاج إزاحات دقيقة؛ هذا الجدول
يتحقق من نص إزاحة (+HH:MM / -HH:MM)، يحوّله دقائق، ويحسب
الفارق بين إزاحتين — بلا ساعة ولا I/O ولا مناطق منطقة/صيف.

العقد:
- الصيغة: علامة اختيارية + ساعتان 00-23 + : + دقيقتان 00-59؛
  غير ذلك ⇒ خطأ صريح.
- التخزين: دقائق موقّعة (-1439..1439)؛ التحويل عكسي مطابق.
- الفارق: بين إزاحتين بالدقائق — يلف عبر اليوم بلا.
- ±00:00 و+00:00 كلاهما صفر.
"""
from __future__ import annotations

__all__ = ["TimezoneOffsetTable", "TimezoneError", "MAX_OFFSET_MINUTES"]


MAX_OFFSET_MINUTES = 24 * 60 - 1  # 1439


class TimezoneError(ValueError):
    """إزاحة زمنية تالفة — رسائل عربية."""


class TimezoneOffsetTable:
    """جدول إزاحات: تحقق وتحويل — حتمي."""

    @staticmethod
    def parse(offset: object) -> int:
        """يحلل نص إزاحة إلى دقائق موقّعة — التالف يرفض."""
        if not isinstance(offset, str):
            raise TimezoneError(f"الإزاحة نص: {offset!r}")
        text = offset.strip()
        if not text:
            raise TimezoneError("الإزاحة فارغة")
        sign = 1
        body = text
        if text[0] in "+-":
            sign = -1 if text[0] == "-" else 1
            body = text[1:]
        parts = body.split(":")
        if len(parts) != 2:
            raise TimezoneError(f"الصيغة ±HH:MM: {offset!r}")
        hours_part, minutes_part = parts
        if len(hours_part) != 2 or len(minutes_part) != 2:
            raise TimezoneError(f"عرض الحقول ثابت HH:MM: {offset!r}")
        if not all(char in "0123456789" for char in hours_part + minutes_part):
            raise TimezoneError(f"أرقام فقط: {offset!r}")
        hours = int(hours_part)
        minutes = int(minutes_part)
        if hours > 23 or minutes > 59:
            raise TimezoneError(f"ساعات ≤23 ودقائق ≤59: {offset!r}")
        total = sign * (hours * 60 + minutes)
        if abs(total) > MAX_OFFSET_MINUTES:
            raise TimezoneError(f"الإزاحة تتجاوز 23:59: {offset!r}")
        return total

    @staticmethod
    def format(total_minutes: object) -> str:
        """يصوغ دقائق موقّعة إلى نص ±HH:MM — خارج المدى ⇒ خطأ."""
        if not isinstance(total_minutes, int) or isinstance(total_minutes, bool):
            raise TimezoneError(f"الدقائق عدد صحيح: {total_minutes!r}")
        if abs(total_minutes) > MAX_OFFSET_MINUTES:
            raise TimezoneError(f"الإزاحة تتجاوز 23:59: {total_minutes}")
        sign = "-" if total_minutes < 0 else "+"
        magnitude = abs(total_minutes)
        hours, minutes = divmod(magnitude, 60)
        return f"{sign}{hours:02d}:{minutes:02d}"

    @staticmethod
    def difference(offset_a: object, offset_b: object) -> int:
        """فارق دقائق بين إزاحتين (أ - ب)."""
        return TimezoneOffsetTable.parse(offset_a) - TimezoneOffsetTable.parse(offset_b)

    @staticmethod
    def convert_clock(clock_minutes: object, from_offset: object, to_offset: object) -> int:
        """يحول دقيقة ساعة من إزاحة لأخرى — لف اليوم بـ mod 1440."""
        if not isinstance(clock_minutes, int) or isinstance(clock_minutes, bool) \
                or not (0 <= clock_minutes < 1440):
            raise TimezoneError(f"دقائق الساعة 0-1439: {clock_minutes!r}")
        delta = TimezoneOffsetTable.difference(to_offset, from_offset)
        return (clock_minutes + delta) % 1440
