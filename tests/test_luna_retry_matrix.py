"""اختبارات مصفوفة إعادة المحاولة: أصناف، تراجع تصاعدي، وحدود."""

import pytest

from modules.core.luna_retry_matrix import (
    CLASS_AUTH,
    CLASS_PERMANENT,
    CLASS_THROTTLED,
    CLASS_TRANSIENT,
    RetryDecider,
    RetryMatrixError,
    RetryPolicy,
    render_matrix,
)


# -- الإعداد ------------------------------------------------------------------

def test_policy_validation_codes():
    with pytest.raises(RetryMatrixError) as zero:
        RetryPolicy(max_attempts=0)
    assert zero.value.code == "max_attempts_invalid"
    with pytest.raises(RetryMatrixError) as bad_delay:
        RetryPolicy(base_delay_ms=30_000, max_delay_ms=100)
    assert bad_delay.value.code == "delay_range_invalid"
    with pytest.raises(RetryMatrixError) as bad_mult:
        RetryPolicy(multiplier=11)
    assert bad_mult.value.code == "multiplier_invalid"


# -- القرارات -----------------------------------------------------------------

def test_permanent_and_auth_never_retry():
    decider = RetryDecider(RetryPolicy(max_attempts=5))
    for klass in (CLASS_PERMANENT, CLASS_AUTH):
        decision = decider.decide(klass, attempt=1)
        assert decision.decision == "stop"
        assert decision.reason == "class_not_retryable"
        assert decision.delay_ms == 0


def test_transient_retries_within_budget_then_stops():
    decider = RetryDecider(RetryPolicy(max_attempts=3, base_delay_ms=100, multiplier=2, max_delay_ms=10_000))
    first = decider.decide(CLASS_TRANSIENT, attempt=1)
    assert first.will_retry and first.delay_ms == 100
    second = decider.decide(CLASS_TRANSIENT, attempt=2)
    assert second.will_retry and second.delay_ms == 200
    exhausted = decider.decide(CLASS_TRANSIENT, attempt=3)
    assert not exhausted.will_retry
    assert exhausted.reason == "budget_exhausted"


def test_throttled_respects_reported_delay_and_caps():
    decider = RetryDecider(RetryPolicy(max_delay_ms=5_000))
    respected = decider.decide(CLASS_THROTTLED, attempt=1, reported_delay_ms=2_000)
    assert respected.will_retry and respected.delay_ms == 2_000
    assert respected.reason == "throttle_respected"
    capped = decider.decide(CLASS_THROTTLED, attempt=1, reported_delay_ms=99_000)
    assert capped.delay_ms == 5_000
    assert capped.reason == "delay_capped"
    fallback = decider.decide(CLASS_THROTTLED, attempt=1, reported_delay_ms=0)
    assert fallback.will_retry and fallback.reason == "backoff"


def test_backoff_caps_at_policy_max():
    decider = RetryDecider(RetryPolicy(max_attempts=6, base_delay_ms=1_000, multiplier=2, max_delay_ms=4_000))
    assert decider.decide(CLASS_TRANSIENT, attempt=1).delay_ms == 1_000
    assert decider.decide(CLASS_TRANSIENT, attempt=2).delay_ms == 2_000
    assert decider.decide(CLASS_TRANSIENT, attempt=3).delay_ms == 4_000
    assert decider.decide(CLASS_TRANSIENT, attempt=4).delay_ms == 4_000  # السقف


def test_decide_argument_validation():
    decider = RetryDecider()
    cases = [
        ("mystery", 1, 0, "class_invalid"),
        (CLASS_TRANSIENT, 0, 0, "attempt_invalid"),
        (CLASS_TRANSIENT, -2, 0, "attempt_invalid"),
        (CLASS_TRANSIENT, 1, -1, "reported_delay_invalid"),
    ]
    for klass, attempt, delay, expected in cases:
        with pytest.raises(RetryMatrixError) as err:
            decider.decide(klass, attempt=attempt, reported_delay_ms=delay)
        assert err.value.code == expected


# -- المصفوفة والعرض ----------------------------------------------------------

def test_matrix_rows_cover_all_classes_and_attempts():
    decider = RetryDecider(RetryPolicy(max_attempts=3))
    rows = decider.matrix()
    assert [row[0] for row in rows] == [CLASS_TRANSIENT, CLASS_PERMANENT, CLASS_THROTTLED, CLASS_AUTH]
    transient = rows[0]
    assert transient[1] == "retry:1000"
    assert transient[3] == "stop:0"      # المحاولة الثالثة = نهاية الميزانية
    permanent = rows[1]
    assert set(permanent[1:]) == {"stop:0"}


def test_render_matrix_deterministic_arabic():
    decider = RetryDecider(RetryPolicy(max_attempts=2, base_delay_ms=100))
    once = render_matrix(decider)
    assert once == render_matrix(decider)
    assert once.startswith("مصفوفة إعادة المحاولة — محاولات: 2 | أساس: 100 | سقف: 30000")
    assert "- permanent → stop:0 | stop:0" in once
    with pytest.raises(RetryMatrixError):
        render_matrix("nope")  # type: ignore[arg-type]
