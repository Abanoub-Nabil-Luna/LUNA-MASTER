"""اختبارات سجل القرارات: تحقق صارم، فلاتر حتمية، وسقف أرشفة."""

import pytest

from modules.core.luna_decision_log import (
    DecisionEntry,
    DecisionLog,
    DecisionLogError,
    RejectedAlternative,
    render_log,
)


def _alt(option="الانتظار", because="يؤخر الإطلاق"):
    return RejectedAlternative(option=option, rejected_because=because)


def _entry(subject="التخزين", actor="مالك", at_ms=100, alternatives=()):
    return DecisionEntry(
        subject=subject, decision="اعتماد SQLite", actor=actor,
        reason="خفيف وبلا خدمة منفصلة", at_ms=at_ms, alternatives=alternatives,
    )


# -- التحقق -------------------------------------------------------------------

def test_entry_validation_codes():
    cases = [
        (_entry(subject="  "), "subject_invalid"),
        (DecisionEntry(subject="ع", decision="", actor="أ", reason="سبب", at_ms=0), "decision_invalid"),
        (DecisionEntry(subject="ع", decision="قرار", actor="", reason="سبب", at_ms=0), "actor_invalid"),
        (DecisionEntry(subject="ع", decision="قرار", actor="أ", reason="  ", at_ms=0), "reason_invalid"),
        (_entry(at_ms=-1), "time_invalid"),
    ]
    for entry, expected in cases:
        with pytest.raises(DecisionLogError) as err:
            entry.__post_init__()
        assert err.value.code == expected


def test_alternative_requires_rejection_reason():
    with pytest.raises(DecisionLogError) as empty_reason:
        RejectedAlternative(option="بديل", rejected_because="  ")
    assert empty_reason.value.code == "rejection_reason_invalid"
    with pytest.raises(DecisionLogError) as empty_option:
        RejectedAlternative(option="", rejected_because="سبب")
    assert empty_option.value.code == "option_invalid"


def test_duplicate_alternatives_rejected():
    with pytest.raises(DecisionLogError) as err:
        _entry(alternatives=(_alt(), _alt(option="الانتظار", because="سبب آخر"))).__post_init__()
    assert err.value.code == "alternative_duplicate"


# -- الإلحاق والسقف ------------------------------------------------------------

def test_append_only_and_cap_evicts_oldest():
    log = DecisionLog()
    for index in range(3):
        log.append(_entry(subject="م{}".format(index), at_ms=index))
    assert [entry.subject for entry in log.entries()] == ["م0", "م1", "م2"]
    # السقف: نملى بـ 500 ثم نتحقق من إزاحة الأقدم.
    for index in range(3, 501):
        log.append(_entry(subject="م{}".format(index), at_ms=index))
    assert len(log) == 500
    assert log.entries()[0].subject == "م1"      # الأقدم أُزيح
    assert log.entries()[-1].subject == "م500"


def test_append_rejects_wrong_type():
    log = DecisionLog()
    with pytest.raises(DecisionLogError) as err:
        log.append("قرار نصي")  # type: ignore[arg-type]
    assert err.value.code == "entry_invalid"


# -- الفلاتر ------------------------------------------------------------------

def test_filters_by_subject_and_actor_preserve_order():
    log = DecisionLog()
    log.append(_entry(subject="التخزين", actor="مالك", at_ms=1))
    log.append(_entry(subject="الشبكة", actor="مساعد", at_ms=2))
    log.append(_entry(subject="التخزين", actor="مساعد", at_ms=3))
    storage = log.by_subject("التخزين")
    assert [entry.at_ms for entry in storage] == [1, 3]
    assistant = log.by_actor("مساعد")
    assert [entry.at_ms for entry in assistant] == [2, 3]
    with pytest.raises(DecisionLogError) as empty_subject:
        log.by_subject("   ")
    assert empty_subject.value.code == "subject_invalid"


def test_without_alternatives_transparency_review():
    log = DecisionLog()
    log.append(_entry(subject="موثق", alternatives=(_alt(),)))
    log.append(_entry(subject="بلا-بدائل", at_ms=2))
    assert [entry.subject for entry in log.without_alternatives()] == ["بلا-بدائل"]


# -- العرض الحتمي -------------------------------------------------------------

def test_render_log_deterministic_arabic():
    log = DecisionLog()
    log.append(_entry(alternatives=(_alt(),)))
    once = render_log(log.entries())
    assert once == render_log(log.entries())
    assert once.startswith("سجل القرارات — قرارات: 1")
    assert "- [100] التخزين — اعتماد SQLite (بواسطة: مالك، بسبب: خفيف وبلا خدمة منفصلة)" in once
    assert "× بديل مرفوض: الانتظار — يؤخر الإطلاق" in once
    with pytest.raises(DecisionLogError):
        render_log(["nope"])  # type: ignore[arg-type]
