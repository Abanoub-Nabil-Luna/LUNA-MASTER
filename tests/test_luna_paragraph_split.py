"""اختبارات luna_paragraph_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_paragraph_split import (
    join_paragraphs,
    paragraph_count,
    shortest_paragraph,
    split_paragraphs,
    words_per_paragraph,
)


def test_split():
    text = "الفقرة الأولى\nسطر ثانٍ\n\nالفقرة الثانية"
    paragraphs = split_paragraphs(text)
    assert len(paragraphs) == 2
    assert paragraphs[0] == "الفقرة الأولى\nسطر ثانٍ"
    assert paragraphs[1] == "الفقرة الثانية"


def test_edge_cases():
    assert split_paragraphs("") == []
    assert split_paragraphs("\n\n\n") == []
    assert paragraph_count("واحدة") == 1


def test_shortest():
    text = "كلمتان هنا\n\nكلمة"
    assert shortest_paragraph(text) == "كلمة"
    assert shortest_paragraph("") is None


def test_word_counts():
    assert words_per_paragraph("a b\n\nc") == [2, 1]


def test_join():
    assert join_paragraphs(["a", "b"]) == "a\n\nb"
    assert join_paragraphs(["a"], separator="-") == "a"
