"""luna_diacritics — تحليل ومعالجة التشكيل العربي على مستوى الحرف.

عدّ الحركات، إزالة انتقائية، وإحصاء لكل حرف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

MARKS = {
    "fatha": "\u064E", "damma": "\u064F", "kasra": "\u0650",
    "sukun": "\u0652", "shadda": "\u0651", "tanween_fath": "\u064B",
    "tanween_damm": "\u064C", "tanween_kasr": "\u064D",
}
_ALL_MARKS = _re.compile("[" + "".join(MARKS.values()) + "]")


def has_diacritics(text):
    "هل يحتوي النص على أي تشكيل؟"
    return _ALL_MARKS.search(str(text or "")) is not None


def count_marks(text):
    "عدد محارف التشكيل."
    return len(_ALL_MARKS.findall(str(text or "")))


def strip_all(text):
    "إزالة كل التشكيل."
    return _ALL_MARKS.sub("", str(text or ""))


def strip_except_shadda(text):
    "يحذف الحركات ويحفظ الشدة (مفيد لصرف بسيط)."
    keep = MARKS["shadda"]
    return "".join(ch for ch in str(text or "") if not _ALL_MARKS.match(ch) or ch == keep)


def strip_marks(marks, text):
    "يحذف أنواع محددة من الحركات بأسمائها."
    targets = set()
    for name in marks:
        if name not in MARKS:
            raise ValueError("unknown mark: " + name)
        targets.add(MARKS[name])
    return "".join(ch for ch in str(text or "") if ch not in targets)


def mark_counts(text):
    "قاموس عد كل نوع حركة."
    counts = {}
    for name, ch in MARKS.items():
        n = str(text or "").count(ch)
        if n:
            counts[name] = n
    return counts


def per_letter(text):
    "قائمة أزواج (حرف أساسي، قائمة حركاته) بالترتيب."
    out = []
    for ch in str(text or ""):
        if _ALL_MARKS.match(ch):
            if out:
                out[-1][1].append(ch)
        else:
            out.append((ch, []))
    return out


def letters_only(text):
    "الحروف الأساسية فقط بدون أي حركات."
    return [pair[0] for pair in per_letter(text)]


def fully_diacritized_ratio(text):
    "نسبة الحروف المشكّلة من إجمالي الحروف (بدون الشدة وحدها)."
    pairs = per_letter(text)
    letters = [p for p in pairs if p[0].isalpha()]
    if not letters:
        return 0.0
    vocalized = sum(1 for _base, marks in letters if marks)
    return vocalized / len(letters)


def add_sukun_to_consonant_end(text):
    "يضيف سكونًا لآخر حرف إن لم يكن مشكولًا (تبسيط)."
    pairs = per_letter(str(text or ""))
    if not pairs:
        return text
    base, marks = pairs[-1]
    if not base.isalpha() or marks:
        return text
    rebuilt = []
    for b, ms in pairs[:-1]:
        rebuilt.append(b + "".join(ms))
    return "".join(rebuilt) + base + MARKS["sukun"]


__all__ = [
    "MARKS", "has_diacritics", "count_marks", "strip_all",
    "strip_except_shadda", "strip_marks", "mark_counts", "per_letter",
    "letters_only", "fully_diacritized_ratio", "add_sukun_to_consonant_end",
]
