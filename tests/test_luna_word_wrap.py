"""اختبارات لفّ الأسطر: قطع عند المسافات فقط، رفض الكلمة الطويلة، حتمية."""

import pytest

from modules.core.luna_word_wrap import (
    WrapError,
    wrap_report,
    wrap_text,
    wrapped_stats,
)


# -- اللف ---------------------------------------------------------------------

def test_wraps_at_spaces_only():
    lines = wrap_text("السطر الأول هنا والثاني يليه", width=10)
    assert all(len(line) <= 10 for line in lines)
    joined = " ".join(lines)
    # كل الكلمات محفوظة بالترتيب.
    assert joined == "السطر الأول هنا والثاني يليه"


def test_no_mid_word_cutting():
    with pytest.raises(WrapError) as long_word:
        wrap_text("كلمة-طويلة-جدا", width=6)
    assert long_word.value.code == "word_exceeds_width"
    # كلمة تساوي العرض بالضبط مقبولة.
    exact = wrap_text("خمسة", width=5)
    assert exact == ("خمسة",)


def test_empty_and_newlines_preserved_as_single_blank():
    assert wrap_text("", width=10) == ()
    assert wrap_text("   ", width=10) == ()
    lines = wrap_text("أول\n\nثاني", width=10)
    assert lines == ("أول", "", "ثاني")


def test_exact_fit_lines():
    lines = wrap_text("أأأ ببب ججج", width=3)
    assert lines == ("أأأ", "ببب", "ججج")
    lines7 = wrap_text("أأأأ ببب", width=8)
    assert lines7 == ("أأأأ ببب",)


def test_wrap_validation_codes():
    with pytest.raises(WrapError) as wrong_type:
        wrap_text(5, width=10)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"
    with pytest.raises(WrapError) as narrow:
        wrap_text("نص", width=3)
    assert narrow.value.code == "width_invalid"
    with pytest.raises(WrapError) as too_wide:
        wrap_text("نص", width=201)
    assert too_wide.value.code == "width_invalid"


# -- الإحصاءات ----------------------------------------------------------------

def test_wrapped_stats_exact():
    lines = wrap_text("واحد اثنان ثلاثة أربعة", width=11)
    stats = wrapped_stats(lines)
    assert stats.lines == len(lines)
    assert stats.longest == max(len(line) for line in lines)
    assert stats.words == 4
    with pytest.raises(WrapError) as wrong_type:
        wrapped_stats("أسطر")  # type: ignore[arg-type]
    assert wrong_type.value.code == "lines_invalid"
    assert wrapped_stats(()).words == 0


# -- التقرير الحتمي -------------------------------------------------------------

def test_wrap_report_deterministic_arabic():
    once = wrap_report("نص قصير للف", width=20)
    assert once == wrap_report("نص قصير للف", width=20)
    assert once.startswith("لفّ النص — أسطر: 1 | أطول: 11 | كلمات: 3 | العرض: 20")
    assert "| نص قصير للف" in once
    with pytest.raises(WrapError):
        wrap_report("نص", width=2)
