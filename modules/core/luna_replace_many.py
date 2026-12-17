"""luna_replace_many — استبدالات متعددة دفعة واحدة.

جدول بدائل آمن الترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def replace_many(text, replacements):
        "يطبق جدول استبدالات بترتيب الإدراج."
        text = str(text)
        for old, new in replacements:
                if not old:
                        continue
                text = text.replace(old, new)
        return text


def replace_map(text, mapping):
        "استبدالات من قاموس."
        return replace_many(text, list(mapping.items()))


def normalize_arabic_digits(text):
        "يحول الأرقام العربية إلى لاتينية."
        table = {
                "\u0660": "0", "\u0661": "1", "\u0662": "2", "\u0663": "3", "\u0664": "4",
                "\u0665": "5", "\u0666": "6", "\u0667": "7", "\u0668": "8", "\u0669": "9",
        }
        return replace_map(text, table)


def to_arabic_digits(text):
        "يحول الأرقام اللاتينية إلى عربية شرقية."
        table = {
                "0": "\u0660", "1": "\u0661", "2": "\u0662", "3": "\u0663", "4": "\u0664",
                "5": "\u0665", "6": "\u0666", "7": "\u0667", "8": "\u0668", "9": "\u0669",
        }
        return replace_map(text, table)


def strip_chars_set(text, chars):
        "يحذف مجموعة أحرف من كل النص."
        chars = set(str(chars))
        return "".join(ch for ch in str(text) if ch not in chars)


def translate_letters(text, source, target):
        "ترجمة حرف بحرف بين سلسلتين متساويتين."
        source = str(source)
        target = str(target)
        if len(source) != len(target):
                raise ValueError("letter tables must be equal length")
        table = dict(zip(source, target))
        return "".join(table.get(ch, ch) for ch in str(text))


def replace_once_each(text, replacements):
        "يستبدل أول ظهور فقط لكل زوج."
        text = str(text)
        for old, new in replacements:
                if not old:
                        continue
                text = text.replace(old, new, 1)
        return text


def count_replacements(text, replacements):
        "يعد الظهورات قبل الاستبدال."
        text = str(text)
        counts = []
        for old, _new in replacements:
                if not old:
                        counts.append(0)
                        continue
                counts.append(text.count(old))
        return counts


__all__ = [
        "replace_many", "replace_map", "normalize_arabic_digits",
        "to_arabic_digits", "strip_chars_set", "translate_letters",
        "replace_once_each", "count_replacements",
]
