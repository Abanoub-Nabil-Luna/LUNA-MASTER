"""Tests for the fitness exercise validator."""

import pytest

from modules.generated.fitness.validator_fitness import (
    to_key,
    validate_exercise,
    validation_report,
)


def test_accepts_normal_value():
    assert validate_exercise("مسافة صحيح")


def test_rejects_empty_and_whitespace():
    assert not validate_exercise("")
    assert not validate_exercise("   ")
    assert not validate_exercise(None)


def test_rejects_too_short():
    assert not validate_exercise("ا" * max(0, 2 - 1))


def test_rejects_too_long():
    assert not validate_exercise("ا" * (60 + 1))


def test_rejects_control_characters():
    assert not validate_exercise("سليم\x00نص")


def test_to_key_folds_variants():
    assert to_key("شَجَرَة") == to_key("شجره")
    assert to_key("على") == to_key("علي")


def test_report_splits_and_dedupes():
    report = validation_report(["مسافة أول", " مسافة أول ", "", "ا" * (60 + 5)])
    assert len(report["accepted"]) == 1
    assert report["rejected"], "empty/long entries must be rejected"
