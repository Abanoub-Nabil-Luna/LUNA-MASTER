"""اختبارات سلّم المواعيد: درجات محققة، تقييم حتمي، وحدود صارمة."""

import pytest

from modules.core.luna_deadline_ladder import (
    DeadlineRung,
    LadderBoard,
    LadderError,
    Obligation,
    evaluate,
    render_board,
)


def _rung(name="notice", offset_ms=100):
    return DeadlineRung(name=name, offset_ms=offset_ms)


def _obligation(key="task-1", anchor_ms=1000, rungs=None):
    if rungs is None:
        rungs = (_rung("notice", 100), _rung("due", 500), _rung("escalate", 900))
    return Obligation(key=key, anchor_ms=anchor_ms, rungs=rungs)


# -- البناء والتحقق -----------------------------------------------------------

def test_obligation_validation_codes():
    cases = [
        (_obligation(key="  "), "key_invalid"),
        (_obligation(anchor_ms=-1), "anchor_invalid"),
        (_obligation(rungs=()), "rungs_invalid"),
        (_obligation(rungs=(_rung("notice", 100), _rung("notice", 200))), "rung_name_duplicate"),
        (_obligation(rungs=(_rung("due", 500), _rung("notice", 100))), "rungs_unsorted"),
        (_obligation(rungs=(_rung("escalate", 10**20),)), "ladder_too_long"),
        (DeadlineRung(name="mystery", offset_ms=1), "rung_name_invalid"),
        (DeadlineRung(name="due", offset_ms=-1), "rung_offset_invalid"),
    ]
    for spec, expected in cases:
        if isinstance(spec, DeadlineRung):
            with pytest.raises(LadderError) as err:
                DeadlineRung(name=spec.name, offset_ms=spec.offset_ms)
        else:
            with pytest.raises(LadderError) as err:
                Obligation(key=spec.key, anchor_ms=spec.anchor_ms, rungs=spec.rungs)
        assert err.value.code == expected


def test_too_many_rungs_rejected():
    rungs = tuple(_rung(name) for name in ["notice", "due", "escalate"])
    with pytest.raises(LadderError) as err:
        Obligation(key="k", anchor_ms=0, rungs=rungs + rungs)
    assert err.value.code == "rung_name_duplicate"  # التكرار يُكتشف قبل السقف هنا
    doubled = (_rung("notice", 10), _rung("due", 20), _rung("escalate", 30),
               _rung("notice", 40))
    with pytest.raises(LadderError) as dup:
        Obligation(key="k", anchor_ms=0, rungs=doubled)
    assert dup.value.code == "rung_name_duplicate"


# -- التقييم ------------------------------------------------------------------

def test_evaluate_states_across_the_ladder():
    obligation = _obligation(anchor_ms=1000)
    # قبل كل شيء: كل الدرجات معلقة.
    early = evaluate(obligation, now_ms=1000)
    assert [state.state for state in early.rung_states] == ["pending", "pending", "pending"]
    assert early.next_deadline_ms == 1100 and early.ms_until_next == 100
    # عند الاستحقاق بالضبط: الدرجة الثانية مستحقة (الآن + 1 >= الموعد).
    at_due = evaluate(obligation, now_ms=1499)
    assert at_due.rung_states[0].state == "breached"
    assert at_due.rung_states[1].state == "due"
    # بعد كل الدرجات: الكل مكسور وأول مكسور notice.
    late = evaluate(obligation, now_ms=5000)
    assert late.first_breached == "notice"
    assert all(state.state == "breached" for state in late.rung_states)
    assert late.next_deadline_ms is None


def test_evaluate_boundary_due_vs_breached():
    obligation = _obligation(rungs=(_rung("due", 100),))
    assert evaluate(obligation, now_ms=1099).rung_states[0].state == "due"
    assert evaluate(obligation, now_ms=1100).rung_states[0].state == "breached"


def test_evaluate_argument_validation():
    with pytest.raises(LadderError) as wrong_type:
        evaluate("nope", now_ms=0)  # type: ignore[arg-type]
    assert wrong_type.value.code == "obligation_invalid"
    with pytest.raises(LadderError) as bad_time:
        evaluate(_obligation(), now_ms=-5)
    assert bad_time.value.code == "time_invalid"


# -- اللوحة -------------------------------------------------------------------

def test_board_register_and_breached_keys_sorted():
    board = LadderBoard()
    board.register(_obligation(key="z-task", anchor_ms=0))
    board.register(_obligation(key="a-task", anchor_ms=0))
    with pytest.raises(LadderError) as err:
        board.register(_obligation(key="z-task"))
    assert err.value.code == "key_duplicate"
    assert len(board) == 2
    assert board.breached_keys(now_ms=10**9) == ("a-task", "z-task")
    assert board.breached_keys(now_ms=0) == ()


def test_evaluate_all_deterministic_order():
    board = LadderBoard()
    board.register(_obligation(key="b", anchor_ms=0, rungs=(_rung("due", 10),)))
    board.register(_obligation(key="a", anchor_ms=0, rungs=(_rung("due", 20),)))
    verdicts = board.evaluate_all(now_ms=15)
    assert [verdict.key for verdict in verdicts] == ["a", "b"]
    assert verdicts[0].rung_states[0].state == "due"
    assert verdicts[1].rung_states[0].state == "breached"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_board_deterministic_arabic():
    board = LadderBoard()
    board.register(_obligation(key="مهمة", anchor_ms=1000))
    once = render_board(board, now_ms=1500)
    assert once == render_board(board, now_ms=1500)
    assert once.startswith("لوحة المواعيد — التزامات: 1 | الآن: 1500")
    assert "- مهمة — notice:مكسورة, due:مستحقة الآن, escalate:معلقة" in once
    with pytest.raises(LadderError):
        render_board("nope", now_ms=0)  # type: ignore[arg-type]
