"""Tests for the shopping item validator."""

import pytest

from modules.generated.shopping.validator_shopping import (
    to_key,
    validate_item,
    validation_report,
)


def test_accepts_normal_value():
    assert validate_item("سعر صحيح")


def test_rejects_empty_and_whitespace():
    assert not validate_item("")
    assert not validate_item("   ")
    assert not validate_item(None)


def test_rejects_too_short():
    assert not validate_item("ا" * max(0, 1 - 1))


def test_rejects_too_long():
    assert not validate_item("ا" * (80 + 1))


def test_rejects_control_characters():
    assert not validate_item("سليم\x00نص")


def test_to_key_folds_variants():
    assert to_key("شَجَرَة") == to_key("شجره")
    assert to_key("على") == to_key("علي")


def test_report_splits_and_dedupes():
    report = validation_report(["سعر أول", " سعر أول ", "", "ا" * (80 + 5)])
    assert len(report["accepted"]) == 1
    assert report["rejected"], "empty/long entries must be rejected"
