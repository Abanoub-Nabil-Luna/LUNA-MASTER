"""luna_title_case_text — حالة العنوان.

كبّر بدايات الكلمات بقواعد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MINOR_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "in",
               "of", "on", "or", "the", "to", "up"}


def title_case(text, minor_words=None):
        "حالة عنوان بأسلوب إنجليزي."
        minor = MINOR_WORDS if minor_words is None else {str(w).lower() for w in minor_words}
        words = str(text).split()
        out = []
        for index, word in enumerate(words):
                lowered = word.lower()
                if index != 0 and lowered in minor:
                        out.append(lowered)
                else:
                        out.append(lowered.capitalize())
        return " ".join(out)


def capitalize_each(text):
        "يكبّر أول حرف لكل كلمة بلا استثناءات."
        return " ".join(word.capitalize() for word in str(text).split())


def upper_acronyms(text, acronyms):
        "يكبّر الاختصارات المحددة."
        acronyms = {str(a).upper() for a in acronyms}
        words = []
        for word in str(text).split():
                if word.upper() in acronyms:
                        words.append(word.upper())
                else:
                        words.append(word)
        return " ".join(words)


def word_is_title(word):
        "هل الكلمة بحالة عنوان؟"
        word = str(word)
        if not word:
                return False
        return word[0].isupper() and word[1:].islower() or len(word) == 1 and word.isupper()


def sentence_to_title_lines(text, width=40):
        "يقسم عنوانًا لأسطر بعرض محدد."
        text = str(text)
        width = int(width)
        if width <= 0:
                raise ValueError("width must be positive")
        lines = []
        current = []
        current_len = 0
        for word in text.split():
                extra = len(word) + (1 if current else 0)
                if current_len + extra > width and current:
                        lines.append(" ".join(current))
                        current = [word]
                        current_len = len(word)
                else:
                        current.append(word)
                        current_len += extra
        if current:
                lines.append(" ".join(current))
        return lines


__all__ = [
        "title_case", "capitalize_each", "upper_acronyms",
        "word_is_title", "sentence_to_title_lines", "MINOR_WORDS",
]
