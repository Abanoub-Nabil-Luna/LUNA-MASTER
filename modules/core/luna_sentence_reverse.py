"""luna_sentence_reverse — عكس الجمل.

كلمات معكوسة مع الحفاظ على التنسيق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def reverse_words_order(text):
        "يعكس ترتيب الكلمات مع تطبيع الفراغات."
        return " ".join(reversed(str(text).split()))


def reverse_keep_spaces(text):
        "يعكس الكلمات مع الحفاظ على الفراغات كما هي."
        text = str(text)
        words = text.split(" ")
        return " ".join(reversed(words))


def reverse_each_word(text):
        "يعكس حروف كل كلمة بلا تغيير ترتيبها."
        return " ".join(word[::-1] for word in str(text).split())


def word_positions(text):
        "مواضع بداية الكلمات."
        text = str(text)
        positions = []
        in_word = False
        for index, char in enumerate(text):
                if not char.isspace() and not in_word:
                        positions.append(index)
                        in_word = True
                elif char.isspace():
                        in_word = False
        return positions


def sentence_case(text):
        "أول حرف من كل جملة كبير."
        text = str(text)
        out = []
        capitalize_next = True
        for char in text:
                if capitalize_next and char.isalpha():
                        out.append(char.upper())
                        capitalize_next = False
                else:
                        out.append(char)
                if char in ".!?":
                        capitalize_next = True
        return "".join(out)


__all__ = [
        "reverse_words_order", "reverse_keep_spaces", "reverse_each_word",
        "word_positions", "sentence_case",
]
