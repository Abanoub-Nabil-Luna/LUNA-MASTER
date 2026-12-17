# -*- coding: utf-8 -*-
"""قواعد مقارنة الإصدارات (S-ADJ) — أرقام وأولية معاينة حتمية.

مقارنة الإصدارات تحتاج قواعد صارمة؛ هذه الوحدة تحلل
"1.2.3" إلى أجزاء، تعامل المعاينة (beta/rc) أصغر من
الرسمية، وترتب قائمة إصدارات — حتمية بلا ساعة ولا I/O.

العقد:
- الصيغة: major.minor.patch (أرقام موجبة) + معاينة اختيارية
  {a|b|rc}{رقم} بعد شرطة — غير ذلك ⇒ خطأ صريح.
- الترتيب: الأرقام ثم (معاينة < رسمية)؛ rc رقميًا (rc2>rc1).
- المقارنة: -1/0/1؛ الفرز حتمي بالقائمة.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["VersionCompareRules", "VersionError", "PRE_RELEASE_KINDS", "parse_version"]


PRE_RELEASE_KINDS = {"a": 0, "b": 1, "rc": 2}


class VersionError(ValueError):
    """إصدار تالف — رسائل عربية."""


@dataclass(frozen=True)
class ParsedVersion:
    """إصدار محلل: ثلاثية + معاينة اختيارية."""

    major: int
    minor: int
    patch: int
    pre_kind: "str"
    pre_num: int

    def key(self) -> "tuple":
        pre_rank = 1 if self.pre_kind is None else 0
        pre_index = 0 if self.pre_kind is None else PRE_RELEASE_KINDS[self.pre_kind] * 1000 + self.pre_num
        return (self.major, self.minor, self.patch, pre_rank, pre_index)


def parse_version(text: object) -> ParsedVersion:
    """يحلل نص إصدار — التالف يرفض بأسبابه."""
    if not isinstance(text, str):
        raise VersionError(f"الإصدار نص: {text!r}")
    raw = text.strip()
    if not raw:
        raise VersionError("الإصدار فارغ")
    core, pre_kind, pre_num = raw, None, 0
    if "-" in raw:
        core, suffix = raw.split("-", 1)
        suffix = suffix.strip().lower()
        matched = False
        for kind in PRE_RELEASE_KINDS:
            if suffix.startswith(kind):
                rest = suffix[len(kind):]
                if rest == "":
                    pre_kind, pre_num, matched = kind, 0, True
                elif rest.isdigit():
                    pre_kind, pre_num, matched = kind, int(rest), True
                break
        if not matched:
            raise VersionError(f"معاينة غير معروفة: {suffix!r}")
    parts = core.split(".")
    if len(parts) != 3:
        raise VersionError(f"ثلاثية major.minor.patch: {raw!r}")
    numbers = []
    for part in parts:
        if not part.isdigit():
            raise VersionError(f"أرقام فقط: {raw!r}")
        numbers.append(int(part))
    return ParsedVersion(numbers[0], numbers[1], numbers[2], pre_kind, pre_num)


class VersionCompareRules:
    """قواعد مقارنة إصدارات — حتمية."""

    @staticmethod
    def compare(a: object, b: object) -> int:
        """يقارن إصدارين: -1/0/1 — التالف يرفض."""
        version_a = parse_version(a)
        version_b = parse_version(b)
        key_a, key_b = version_a.key(), version_b.key()
        if key_a < key_b:
            return -1
        if key_a > key_b:
            return 1
        return 0

    @staticmethod
    def sort(versions: object, descending: object = False) -> "list":
        """يرتب إصدارات — نصوصًا بترتيب دلالي حتمي."""
        if not isinstance(versions, (list, tuple)):
            raise VersionError("الإصدارات قائمة")
        if not isinstance(descending, bool):
            raise VersionError(f"descending منطقي: {descending!r}")
        parsed = [parse_version(item) for item in versions]
        parsed.sort(key=lambda v: v.key(), reverse=descending)
        return [f"{v.major}.{v.minor}.{v.patch}" +
                (f"-{v.pre_kind}{v.pre_num if v.pre_num else ''}" if v.pre_kind else "")
                for v in parsed]

    @staticmethod
    def is_stable(version: object) -> bool:
        """هل الإصدار رسمي (بلا معاينة)؟"""
        return parse_version(version).pre_kind is None
