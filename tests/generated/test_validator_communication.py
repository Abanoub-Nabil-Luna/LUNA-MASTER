"""Tests for the communication subject validator."""

import pytest

from modules.generated.communication.validator_communication import (
    to_key,
    validate_subject,
    validation_report,
)


def test_accepts_normal_value():
    assert validate_subject("متابعة صحيح")


def test_rejects_empty_and_whitespace():
    assert not validate_subject("")
    assert not validate_subject("   ")
    assert not validate_subject(None)


def test_rejects_too_short():
    assert not validate_subject("ا" * max(0, 2 - 1))


def test_rejects_too_long():
    assert not validate_subject("ا" * (120 + 1))


def test_rejects_control_characters():
    assert not validate_subject("سليم\x00نص")


def test_to_key_folds_variants():
    assert to_key("شَجَرَة") == to_key("شجره")
    assert to_key("على") == to_key("علي")


def test_report_splits_and_dedupes():
    report = validation_report(["متابعة أول", " متابعة أول ", "", "ا" * (120 + 5)])
    assert len(report["accepted"]) == 1
    assert report["rejected"], "empty/long entries must be rejected"
