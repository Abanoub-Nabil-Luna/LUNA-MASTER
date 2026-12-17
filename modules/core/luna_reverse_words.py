"""luna_reverse_words — عكس الكلمات والجمل.

ترتيب معكوس مع حماية العربية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def reverse_words(text):
        "يعكس ترتيب الكلمات."
        return " ".join(reversed(str(text).split()))


def reverse_letters(text):
        "يعكس الأحرف كاملة."
        return str(text)[::-1]


def reverse_each_word(text):
        "يعكس أحرف كل كلمة مع حفظ المواضع."
        return " ".join(word[::-1] for word in str(text).split())


def reverse_preserve_arabic(text):
        "يعكس الكلمات دون تفكيك الحروف العربية المتصلة."
        words = str(text).split()
        return " ".join(reversed(words))


def reverse_by_delimiter(text, delimiter=","):
        "يعكس أجزاءً مفصولة بفاصل معين."
        parts = str(text).split(str(delimiter))
        return str(delimiter).join(reversed(parts))


def reverse_lines(text):
        "يعكس ترتيب الأسطر."
        return "\n".join(reversed(str(text).splitlines()))


def reverse_pairs(words):
        "يبدل كل كلمتين متجاورتين."
        words = list(words)
        out = []
        for index in range(0, len(words), 2):
                if index + 1 < len(words):
                        out.append(words[index + 1])
                        out.append(words[index])
                else:
                        out.append(words[index])
        return " ".join(out) if words else ""


def is_palindrome_sentence(text):
        "هل الجملة متناظرة بتجاهل الفراغات والحالة؟"
        cleaned = "".join(ch.lower() for ch in str(text) if ch.isalnum())
        return cleaned == cleaned[::-1]


__all__ = [
        "reverse_words", "reverse_letters", "reverse_each_word",
        "reverse_preserve_arabic", "reverse_by_delimiter", "reverse_lines",
        "reverse_pairs", "is_palindrome_sentence",
]
