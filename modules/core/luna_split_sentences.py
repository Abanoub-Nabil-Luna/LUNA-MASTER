"""luna_split_sentences — تقسيم النص إلى جمل.

علامات عربية ولاتينية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

TERMINALS = set(".!?\u061f\u06d4\u061b")


def split_sentences(text, keep_terminal=True):
        "يقسم نصًا إلى جمل."
        sentences = []
        current = []
        text = str(text)
        for char in text:
                current.append(char)
                if char in TERMINALS:
                    sentence = "".join(current).strip()
                    if sentence:
                        sentences.append(sentence if keep_terminal else sentence.rstrip("".join(TERMINALS) + " "))
                    current = []
        tail = "".join(current).strip()
        if tail:
                sentences.append(tail)
        return sentences


def sentence_count(text):
        "عدد الجمل."
        return len(split_sentences(str(text), keep_terminal=False))


def first_sentence(text):
        "الجملة الأولى."
        sentences = split_sentences(text)
        return sentences[0] if sentences else ""


def last_sentence(text):
        "الجملة الأخيرة."
        sentences = split_sentences(text)
        return sentences[-1] if sentences else ""


def average_sentence_length(text):
        "متوسط طول الجملة بالكلمات."
        sentences = split_sentences(text, keep_terminal=False)
        if not sentences:
                return 0.0
        total_words = sum(len(s.split()) for s in sentences)
        return round(total_words / len(sentences), 2)


def longest_sentence(text):
        "أطول جملة بعدد الكلمات."
        sentences = split_sentences(text, keep_terminal=False)
        if not sentences:
                return ""
        return max(sentences, key=lambda s: len(s.split()))


def sentences_with(text, word):
        "الجمل الحاوية لكلمة بعد تطبيع بسيط."
        target = str(word).lower()
        out = []
        for sentence in split_sentences(text, keep_terminal=False):
                words = [w.lower() for w in sentence.split()]
                if target in words:
                        out.append(sentence)
        return out


__all__ = [
        "split_sentences", "sentence_count", "first_sentence",
        "last_sentence", "average_sentence_length", "longest_sentence",
        "sentences_with",
]
