# -*- coding: utf-8 -*-
"""Tests for personal-system UI input and spreadsheet-output safety."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = str(ROOT / "modules" / "core")
if CORE not in sys.path:
    sys.path.insert(0, CORE)

from personal_systems_ui_helpers import parse_numeric_json_object, spreadsheet_safe_text  # noqa: E402


def test_parse_numeric_json_object_accepts_finite_weights():
    assert parse_numeric_json_object('{"cost": 2, "quality": 3.5}', "criteria") == {
        "cost": 2.0,
        "quality": 3.5,
    }


@pytest.mark.parametrize(
    "raw",
    [
        "[]",
        "null",
        "7",
        '{"x": true}',
        '{"x": "2"}',
        '{"x": NaN}',
        '{"x": Infinity}',
        '{"x": -Infinity}',
        '{" x ": 1, "x": 2}',
    ],
)
def test_parse_numeric_json_object_rejects_invalid_shapes_values_and_duplicate_keys(raw):
    with pytest.raises(ValueError):
        parse_numeric_json_object(raw, "criteria")


def test_spreadsheet_safe_text_neutralizes_formula_prefixes():
    for dangerous in ("=1+1", "+SUM(A1:A2)", "-2+3", "@HYPERLINK(\"https://example.test\")", "  =cmd"):
        assert spreadsheet_safe_text(dangerous).startswith("'")


def test_spreadsheet_safe_text_preserves_ordinary_text_and_numbers():
    assert spreadsheet_safe_text("طعام") == "طعام"
    assert spreadsheet_safe_text("2026-12-15") == "2026-12-15"
    assert spreadsheet_safe_text(125.5) == "125.5"
    assert spreadsheet_safe_text(None) == ""
