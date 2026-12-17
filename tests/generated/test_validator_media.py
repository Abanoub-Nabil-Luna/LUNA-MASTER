"""Tests for the media title validator."""

import pytest

from modules.generated.media.validator_media import (
    to_key,
    validate_title,
    validation_report,
)


def test_accepts_normal_value():
    assert validate_title("بودكاست صحيح")


def test_rejects_empty_and_whitespace():
    assert not validate_title("")
    assert not validate_title("   ")
    assert not validate_title(None)


def test_rejects_too_short():
    assert not validate_title("ا" * max(0, 1 - 1))


def test_rejects_too_long():
    assert not validate_title("ا" * (100 + 1))


def test_rejects_control_characters():
    assert not validate_title("سليم\x00نص")


def test_to_key_folds_variants():
    assert to_key("شَجَرَة") == to_key("شجره")
    assert to_key("على") == to_key("علي")


def test_report_splits_and_dedupes():
    report = validation_report(["بودكاست أول", " بودكاست أول ", "", "ا" * (100 + 5)])
    assert len(report["accepted"]) == 1
    assert report["rejected"], "empty/long entries must be rejected"
