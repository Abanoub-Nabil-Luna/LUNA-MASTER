"""اختبارات دفتر الحصص: نافذة منزلقة، رفض دقيق، وحدود مفاتيح."""

import pytest

from modules.core.luna_quota_ledger import (
    ConsumeResult,
    QuotaConfig,
    QuotaLedger,
    QuotaLedgerError,
    render_quota_decision,
)


# -- الإعداد ------------------------------------------------------------------

def test_config_validation_codes():
    with pytest.raises(QuotaLedgerError) as bad_limit:
        QuotaConfig(limit=0, window_ms=1000)
    assert bad_limit.value.code == "limit_invalid"
    with pytest.raises(QuotaLedgerError) as bad_window:
        QuotaConfig(limit=5, window_ms=0)
    assert bad_window.value.code == "window_invalid"
    with pytest.raises(QuotaLedgerError) as bad_keys:
        QuotaConfig(limit=5, window_ms=1000, max_keys=0)
    assert bad_keys.value.code == "max_keys_invalid"
    with pytest.raises(QuotaLedgerError) as bad_type:
        QuotaLedger("nope")  # type: ignore[arg-type]
    assert bad_type.value.code == "config_invalid"


# -- الاستهلاك ----------------------------------------------------------------

def test_consume_until_limit_then_refuse_with_retry_after():
    ledger = QuotaLedger(QuotaConfig(limit=3, window_ms=1000))
    assert ledger.consume("k", 1, now_ms=100).allowed
    assert ledger.consume("k", 1, now_ms=200).allowed
    third = ledger.consume("k", 1, now_ms=300)
    assert third.allowed and third.remaining == 0
    refused = ledger.consume("k", 1, now_ms=400)
    assert refused.refused
    assert refused.retry_after_ms == 1000 - 400 + 100  # سقوط أقدم طابع (100)
    assert refused.used_in_window == 3


def test_window_slides_and_old_usage_expires():
    ledger = QuotaLedger(QuotaConfig(limit=2, window_ms=500))
    assert ledger.consume("k", 2, now_ms=0).allowed
    assert ledger.consume("k", 1, now_ms=200).refused
    # عند 501 يسقط الطابعان 0 (شرط <= أفق النافذة)، فتُفتح حصة جديدة.
    recovered = ledger.consume("k", 2, now_ms=501)
    assert recovered.allowed
    assert ledger.used("k", now_ms=501) == 2


def test_keys_are_isolated():
    ledger = QuotaLedger(QuotaConfig(limit=1, window_ms=1000))
    assert ledger.consume("a", 1, now_ms=0).allowed
    assert ledger.consume("b", 1, now_ms=0).allowed
    assert ledger.consume("a", 1, now_ms=0).refused
    assert ledger.used("b", now_ms=0) == 1


def test_consume_argument_validation():
    ledger = QuotaLedger(QuotaConfig(limit=2, window_ms=1000))
    cases = [
        ("", 1, 0, "key_invalid"),
        ("k", 0, 0, "amount_invalid"),
        ("k", 3, 0, "amount_invalid"),
        ("k", 1, -5, "now_invalid"),
    ]
    for key, amount, now_ms, expected in cases:
        with pytest.raises(QuotaLedgerError) as err:
            ledger.consume(key, amount=amount, now_ms=now_ms)
        assert err.value.code == expected


# -- حدود المفاتيح ------------------------------------------------------------

def test_max_keys_evicts_idlest_then_admits_new():
    ledger = QuotaLedger(QuotaConfig(limit=1, window_ms=1000, max_keys=2))
    ledger.consume("old", 1, now_ms=0)
    ledger.consume("recent", 1, now_ms=500)
    ledger.consume("new", 1, now_ms=600)  # "old" أقدم طابعًا فيُبعد
    assert ledger.keys() == ("new", "recent")
    assert ledger.used("old", now_ms=600) == 0


def test_max_keys_with_all_empty_windows_still_admits():
    ledger = QuotaLedger(QuotaConfig(limit=1, window_ms=10, max_keys=1))
    ledger.consume("a", 1, now_ms=0)
    ledger.consume("a", 1, now_ms=100)  # نافذة "a" فارغة الآن لكن المفتاح محجوز
    ledger.consume("b", 1, now_ms=100)  # يُبعد "a" الخامل ويُدخل "b"
    assert ledger.keys() == ("b",)


# -- العرض الحتمي -------------------------------------------------------------

def test_render_decision_deterministic_arabic():
    ledger = QuotaLedger(QuotaConfig(limit=2, window_ms=1000))
    allowed = ledger.consume("ك", 1, now_ms=0)
    refused = ledger.consume("ك", 5, now_ms=0)
    assert render_quota_decision(allowed) == "حصة ك — مسموح | داخل النافذة: 1 | المتبقي: 1"
    assert render_quota_decision(refused).startswith("حصة ك — مرفوض حتى: ")
    assert render_quota_decision(refused) == render_quota_decision(refused)
    with pytest.raises(QuotaLedgerError):
        render_quota_decision("nope")  # type: ignore[arg-type]
