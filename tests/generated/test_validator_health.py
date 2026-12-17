"""Tests for the health reading_label validator."""

import pytest

from modules.generated.health.validator_health import (
    to_key,
    validate_reading_label,
    validation_report,
)


def test_accepts_normal_value():
    assert validate_reading_label("أعراض صحيح")


def test_rejects_empty_and_whitespace():
    assert not validate_reading_label("")
    assert not validate_reading_label("   ")
    assert not validate_reading_label(None)


def test_rejects_too_short():
    assert not validate_reading_label("ا" * max(0, 2 - 1))


def test_rejects_too_long():
    assert not validate_reading_label("ا" * (60 + 1))


def test_rejects_control_characters():
    assert not validate_reading_label("سليم\x00نص")


def test_to_key_folds_variants():
    assert to_key("شَجَرَة") == to_key("شجره")
    assert to_key("على") == to_key("علي")


def test_report_splits_and_dedupes():
    report = validation_report(["أعراض أول", " أعراض أول ", "", "ا" * (60 + 5)])
    assert len(report["accepted"]) == 1
    assert report["rejected"], "empty/long entries must be rejected"
