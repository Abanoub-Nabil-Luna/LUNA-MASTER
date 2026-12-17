"""luna_text_replace_all — استبدال النصوص.

استبدالات متعددة بالترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def replace_all(text, replacements):
        "يطبق استبدالات بالترتيب؛ replacements: [(قديم, جديد), ...]."
        text = str(text)
        for old, new in replacements:
                if old == "":
                        raise ValueError("empty search string")
                text = text.replace(old, new)
        return text


def replace_count(text, old, new):
        "يستبدل ويعيد (النص, عدد الاستبدالات)."
        text = str(text)
        if old == "":
                raise ValueError("empty search string")
        count = text.count(old)
        return text.replace(old, new), count


def replace_once(text, old, new):
        "يستبدل أول ظهور فقط."
        text = str(text)
        if old == "":
                raise ValueError("empty search string")
        return text.replace(old, new, 1)


def replace_case_insensitive(text, old, new):
        "استبدال بلا حساسية للحالة."
        text = str(text)
        old = str(old)
        if old == "":
                raise ValueError("empty search string")
        lower_text = text.lower()
        lower_old = old.lower()
        result = []
        index = 0
        while True:
                found = lower_text.find(lower_old, index)
                if found < 0:
                        result.append(text[index:])
                        break
                result.append(text[index:found])
                result.append(new)
                index = found + len(old)
        return "".join(result)


def strip_chars(text, chars):
        "يزيل مجموعة حروف من الطرفين."
        return str(text).strip(str(chars))


__all__ = [
        "replace_all", "replace_count", "replace_once",
        "replace_case_insensitive", "strip_chars",
]
