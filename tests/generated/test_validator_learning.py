"""Tests for the learning topic validator."""

import pytest

from modules.generated.learning.validator_learning import (
    to_key,
    validate_topic,
    validation_report,
)


def test_accepts_normal_value():
    assert validate_topic("مهارة صحيح")


def test_rejects_empty_and_whitespace():
    assert not validate_topic("")
    assert not validate_topic("   ")
    assert not validate_topic(None)


def test_rejects_too_short():
    assert not validate_topic("ا" * max(0, 2 - 1))


def test_rejects_too_long():
    assert not validate_topic("ا" * (80 + 1))


def test_rejects_control_characters():
    assert not validate_topic("سليم\x00نص")


def test_to_key_folds_variants():
    assert to_key("شَجَرَة") == to_key("شجره")
    assert to_key("على") == to_key("علي")


def test_report_splits_and_dedupes():
    report = validation_report(["مهارة أول", " مهارة أول ", "", "ا" * (80 + 5)])
    assert len(report["accepted"]) == 1
    assert report["rejected"], "empty/long entries must be rejected"
