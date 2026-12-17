# -*- coding: utf-8 -*-
"""اختبارات جدول الأطر (veio_spinner_frames_table) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_spinner_frames_table.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_spinner_frames_table", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_frames(mod):
    assert mod.frames_count() == 4
    assert len(mod.FRAMES) == 4


def test_frame_zero(mod):
    assert mod.frame_at(0) == mod.FRAMES[0]


def test_frame_cycle(mod):
    assert mod.frame_at(4) == mod.FRAMES[0]
    assert mod.frame_at(5) == mod.FRAMES[1]
    assert mod.frame_at(7) == mod.FRAMES[3]


def test_large_index_cycles(mod):
    assert mod.frame_at(400) == mod.FRAMES[0]


def test_sequence_covers_cycle(mod):
    seq = mod.sequence(6)
    assert seq == [mod.FRAMES[0], mod.FRAMES[1], mod.FRAMES[2], mod.FRAMES[3], mod.FRAMES[0], mod.FRAMES[1]]


def test_sequence_length_exact(mod):
    assert len(mod.sequence(10)) == 10


def test_sequence_min_length(mod):
    assert mod.sequence(1) == [mod.FRAMES[0]]


def test_sequence_max_allowed(mod):
    assert len(mod.sequence(1000)) == 1000


def test_reject_index_negative(mod):
    with pytest.raises(mod.SpinnerError):
        mod.frame_at(-1)


def test_reject_bool_index(mod):
    with pytest.raises(mod.SpinnerError):
        mod.frame_at(True)


def test_reject_zero_sequence(mod):
    with pytest.raises(mod.SpinnerError):
        mod.sequence(0)


def test_reject_oversized_sequence(mod):
    with pytest.raises(mod.SpinnerError):
        mod.sequence(1001)


def test_reject_non_int(mod):
    with pytest.raises(mod.SpinnerError):
        mod.frame_at("0")
    with pytest.raises(mod.SpinnerError):
        mod.sequence(2.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.SpinnerError, ValueError)
