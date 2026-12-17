"""luna_paragraph_split — تقسيم الفقرات.

فصل الفقرات بأسطر فارغة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def split_paragraphs(text):
        "يقسم النص لفقرات بفاصل سطر فارغ."
        paragraphs = []
        current = []
        for line in str(text).splitlines():
                if line.strip():
                        current.append(line.strip())
                elif current:
                        paragraphs.append("\n".join(current))
                        current = []
        if current:
                paragraphs.append("\n".join(current))
        return paragraphs


def paragraph_count(text):
        "عدد الفقرات."
        return len(split_paragraphs(text))


def shortest_paragraph(text):
        "أقصر فقرة بالكلمات."
        paragraphs = split_paragraphs(text)
        if not paragraphs:
                return None
        return min(paragraphs, key=lambda p: len(p.split()))


def words_per_paragraph(text):
        "عدد كلمات كل فقرة."
        return [len(p.split()) for p in split_paragraphs(text)]


def join_paragraphs(paragraphs, separator="\n\n"):
        "يجمع الفقرات بفاصل."
        return str(separator).join(str(p) for p in paragraphs)


__all__ = [
        "split_paragraphs", "paragraph_count", "shortest_paragraph",
        "words_per_paragraph", "join_paragraphs",
]
