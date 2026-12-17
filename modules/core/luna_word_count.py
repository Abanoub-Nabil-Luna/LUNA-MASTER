"""luna_word_count — إحصاء الكلمات والأسطر والفقرات.

مقاييس نصية سريعة بلا مكتبات خارجية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def words(text):
    "قائمة كلمات نظيفة."
    text = str(text or "")
    return [w for w in text.split() if w.strip("،.؟!؛:()[]{}\"'«»")]


def clean_word(word):
    "يزيل علامات الترقيم من حواف الكلمة."
    return str(word).strip("،.؟!؛:()[]{}\"'«»-")


def count_words(text):
    "عدد الكلمات."
    return len(words(text))


def count_lines(text):
    "عدد الأسطر غير الفارغة."
    return sum(1 for line in str(text or "").splitlines() if line.strip())


def count_paragraphs(text):
    "عدد الفقرات (فصل بسطرين)."
    return len(_split_paragraphs(str(text or "")))


def _split_paragraphs(text):
    "تقسيم فقرات داخلي."
    parts = []
    current = []
    for line in text.splitlines():
        if line.strip():
            current.append(line)
        elif current:
            parts.append("\n".join(current))
            current = []
    if current:
        parts.append("\n".join(current))
    return parts


def count_chars(text, with_spaces=True):
    "عدد الحروف."
    text = str(text or "")
    return len(text) if with_spaces else len(text.replace(" ", "").replace("\t", ""))


def reading_time(text, wpm=200):
    "زمن قراءة تقديري بالدقائق."
    wpm = int(wpm)
    if wpm <= 0:
        raise ValueError("wpm must be positive")
    count = count_words(text)
    return max(1, (count + wpm - 1) // wpm)


def longest_line(text):
    "أطول سطر."
    lines = [line for line in str(text or "").splitlines()]
    if not lines:
        return ""
    return max(lines, key=len)


def shortest_word(text):
    "أقصر كلمة."
    all_words = words(text)
    if not all_words:
        return ""
    return min(all_words, key=len)


def avg_word_length(text):
    "متوسط طول الكلمة."
    all_words = words(text)
    if not all_words:
        return 0.0
    return round(sum(len(w) for w in all_words) / len(all_words), 2)


def text_summary(text):
    "ملخص عددي كامل."
    return {
        "words": count_words(text),
        "lines": count_lines(text),
        "paragraphs": count_paragraphs(text),
        "chars": count_chars(text),
        "chars_no_spaces": count_chars(text, with_spaces=False),
        "avg_word_length": avg_word_length(text),
    }


def ngrams(text, size=2):
    "مقاطع كلمات متتالية."
    size = int(size)
    if size < 1:
        raise ValueError("size must be >= 1")
    all_words = words(text)
    return [" ".join(all_words[i:i + size]) for i in range(len(all_words) - size + 1)]


def keyword_density(text, keyword):
    "كثافة كلمة مفتاحية بالنسبة المئوية."
    all_words = words(text)
    if not all_words:
        return 0.0
    hits = sum(1 for w in all_words if clean_word(w).lower() == str(keyword).lower())
    return round(hits * 100.0 / len(all_words), 2)


def unique_word_count(text):
    "عدد الكلمات الفريدة."
    return len(set(clean_word(w).lower() for w in words(text)))


def vocabulary_richness(text):
    "نسبة الغنى المعجمي 0..1."
    total = count_words(text)
    if total == 0:
        return 0.0
    return round(unique_word_count(text) / total, 4)


__all__ = [
    "words", "clean_word", "count_words", "count_lines", "count_paragraphs",
    "count_chars", "reading_time", "longest_line", "shortest_word",
    "avg_word_length", "text_summary", "ngrams", "keyword_density",
    "unique_word_count", "vocabulary_richness",
]
