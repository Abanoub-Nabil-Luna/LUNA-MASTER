# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لبناء اقتباسات الردود."""
import pytest

from modules.core.loky_link_reply_quote import ReplyQuoteBuilder


def test_snippet_flattens_and_caps():
    b = ReplyQuoteBuilder(snippet_cap=20)
    s = b.snippet_of("نص  بأسطر\n\nوكثير   من   الفراغات، وطويل جدًا للاقتصاد الحقيقي")
    assert len(s) <= 20
    assert s.endswith("…")
    assert "\n" not in s
    assert "  " not in s


def test_build_depth_rules():
    b = ReplyQuoteBuilder(max_depth=1)
    q = b.build("m1", "مرحبا", depth=1)
    assert q.depth == 1 and q.snippet == "مرحبا"
    with pytest.raises(ValueError):
        b.build("m2", "نص", depth=2)


def test_blank_id_rejected():
    b = ReplyQuoteBuilder()
    with pytest.raises(ValueError):
        b.build(" ", "نص")


def test_strip_nested_removes_quote_line():
    b = ReplyQuoteBuilder()
    txt = "ردًا على أحمد: النص القديم\nوهذا نصي الجديد"
    assert b.strip_nested(txt) == "وهذا نصي الجديد"
    assert b.strip_nested("سطر عادي") == "سطر عادي"


def test_bar_text_author_fallback():
    b = ReplyQuoteBuilder()
    q = b.build("m", "نص")
    assert b.bar_text(q, "سارة") == "ردًا على سارة: نص"
    assert b.bar_text(q, "  ") == "ردًا على مجهول: نص"


def test_can_render_chain():
    b = ReplyQuoteBuilder(max_depth=2)
    q1 = b.build("m1", "أ", depth=1)
    q2 = b.build("m2", "ب", depth=2)
    assert b.can_render([q1, q2]) is True
    assert b.can_render([q2, q1]) is False
    assert b.can_render([]) is True


def test_validation():
    with pytest.raises(ValueError):
        ReplyQuoteBuilder(snippet_cap=5)
    with pytest.raises(ValueError):
        ReplyQuoteBuilder(max_depth=0)
