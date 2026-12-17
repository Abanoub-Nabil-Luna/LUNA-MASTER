# -*- coding: utf-8 -*-
"""اختبارات ملاحظة الإزاحة الهجرية (luna_hijri_offset_note) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_hijri_offset_note.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_hijri_offset_note", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_supported_offsets(mod):
    assert mod.SUPPORTED_OFFSETS == (-1, 0, 1, 2)


def test_note_table_size(mod):
    assert len(mod.OFFSET_NOTES) == 4


def test_minus_one(mod):
    note = mod.hijri_offset_note(-1)
    assert "سبق" in note


def test_zero_match(mod):
    note = mod.hijri_offset_note(0)
    assert "مطابق" in note


def test_plus_one_late(mod):
    note = mod.hijri_offset_note(1)
    assert "يتأخر" in note


def test_plus_two_late(mod):
    note = mod.hijri_offset_note(2)
    assert "يومين" in note


def test_notes_cautious_wording(mod):
    for days in (-1, 1, 2):
        assert "قد" in mod.hijri_offset_note(days)


def test_reject_minus_two(mod):
    with pytest.raises(mod.HijriNoteError):
        mod.hijri_offset_note(-2)


def test_reject_three(mod):
    with pytest.raises(mod.HijriNoteError):
        mod.hijri_offset_note(3)


def test_message_mentions_range(mod):
    with pytest.raises(mod.HijriNoteError) as excinfo:
        mod.hijri_offset_note(5)
    assert "-1..2" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.HijriNoteError):
        mod.hijri_offset_note(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.HijriNoteError):
        mod.hijri_offset_note("0")


def test_error_is_value_error(mod):
    assert issubclass(mod.HijriNoteError, ValueError)
