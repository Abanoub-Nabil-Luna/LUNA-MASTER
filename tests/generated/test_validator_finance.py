"""Tests for the finance category validator."""

import pytest

from modules.generated.finance.validator_finance import (
    to_key,
    validate_category,
    validation_report,
)


def test_accepts_normal_value():
    assert validate_category("فاتورة صحيح")


def test_rejects_empty_and_whitespace():
    assert not validate_category("")
    assert not validate_category("   ")
    assert not validate_category(None)


def test_rejects_too_short():
    assert not validate_category("ا" * max(0, 2 - 1))


def test_rejects_too_long():
    assert not validate_category("ا" * (40 + 1))


def test_rejects_control_characters():
    assert not validate_category("سليم\x00نص")


def test_to_key_folds_variants():
    assert to_key("شَجَرَة") == to_key("شجره")
    assert to_key("على") == to_key("علي")


def test_report_splits_and_dedupes():
    report = validation_report(["فاتورة أول", " فاتورة أول ", "", "ا" * (40 + 5)])
    assert len(report["accepted"]) == 1
    assert report["rejected"], "empty/long entries must be rejected"
