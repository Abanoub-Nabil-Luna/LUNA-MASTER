"""luna_camel_case — تحويلات أسلوب الكتابة.

snake وcamel وkebab. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SEPARATORS = set("-_ ")


def words_of(text):
    "يقسم إلى كلمات مهما كان الأسلوب."
    text = str(text)
    out = []
    current = []
    previous_kind = ""
    for char in text:
        if char in SEPARATORS:
            if current:
                out.append("".join(current))
                current = []
            previous_kind = "sep"
            continue
        if char.isupper():
            if current and previous_kind in ("lower", "digit"):
                out.append("".join(current))
                current = []
            current.append(char)
            previous_kind = "upper"
        else:
            if current and previous_kind == "upper" and len(current) > 1:
                last = current.pop()
                out.append("".join(current))
                current = [last]
            current.append(char)
            previous_kind = "lower" if char.islower() else "digit"
    if current:
        out.append("".join(current))
    return [word.lower() for word in out]


def to_snake(text):
    "snake_case."
    return "_".join(words_of(text))


def to_kebab(text):
    "kebab-case."
    return "-".join(words_of(text))


def to_camel(text):
    "camelCase."
    words = words_of(text)
    if not words:
        return ""
    return words[0] + "".join(word.capitalize() for word in words[1:])


def to_pascal(text):
    "PascalCase."
    return "".join(word.capitalize() for word in words_of(text))


def to_title_arabic_aware(text):
    "عنوان: أول حرف من كل كلمة كبير دون كسر العربية."
    out = []
    for word in str(text).split(" "):
        if word and word[0].isascii() and word[0].isalpha():
            out.append(word[0].upper() + word[1:])
        else:
            out.append(word)
    return " ".join(out)


def to_constant(text):
    "CONSTANT_CASE."
    return "_".join(word.upper() for word in words_of(text))


def detect_style(text):
    "يكتشف الأسلوب السائد."
    text = str(text)
    if not text.strip():
        return "unknown"
    if "_" in text:
        return "snake" if text == text.lower() else "constant"
    if "-" in text:
        return "kebab"
    if " " in text:
        return "spaced"
    if text[0].isupper():
        return "pascal"
    return "camel"


__all__ = [
    "words_of", "to_snake", "to_kebab", "to_camel", "to_pascal",
    "to_title_arabic_aware", "to_constant", "detect_style",
]
