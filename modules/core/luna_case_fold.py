"""luna_case_fold — تطبيع حالة الأحرف.

إنجليزي وعربي بلا تشكيل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ARABIC_DIACRITICS = set("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652")
ALEF_FORMS = "\u0623\u0625\u0622\u0671"


def fold_arabic(text):
        "يطبع العربية: بلا تشكيل وتوحيد الألف والهمزات."
        out = []
        for char in str(text):
                if char in ARABIC_DIACRITICS:
                        continue
                if char in ALEF_FORMS:
                        out.append("\u0627")
                        continue
                if char == "\u0649":
                        out.append("\u064a")
                        continue
                if char == "\u0629":
                        out.append("\u0647")
                        continue
                out.append(char)
        return "".join(out)


def fold_text(text):
        "تطبيع شامل: حالة إنجليزية + طباعة عربية."
        return fold_arabic(str(text)).lower()


def equal_folded(a, b):
        "هل النصان متطابقان بعد التطبيع؟"
        return fold_text(a) == fold_text(b)


def fold_list(items):
        "يطبّع قائمة نصوص مع إزالة التكرار."
        seen = []
        for item in items:
                folded = fold_text(item)
                if folded not in seen:
                        seen.append(folded)
        return seen


def fold_key(text):
        "مفتاح قاموس مطبّع."
        folded = fold_text(text)
        return " ".join(folded.split())


def starts_with_folded(text, prefix):
        "بداية مطبّعة."
        return fold_text(text).startswith(fold_text(prefix))


def contains_folded(haystack, needle):
        "احتواء بعد التطبيع."
        return fold_text(needle) in fold_text(haystack)


__all__ = [
        "fold_arabic", "fold_text", "equal_folded", "fold_list",
        "fold_key", "starts_with_folded", "contains_folded",
]
