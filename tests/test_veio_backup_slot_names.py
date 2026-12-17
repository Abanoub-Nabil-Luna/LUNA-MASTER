# -*- coding: utf-8 -*-
"""اختبارات خانات النسخ (veio_backup_slot_names) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_backup_slot_names.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_backup_slot_names", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_primary_name(mod):
    assert mod.slot_name(0) == "النسخة الرئيسية"


def test_slot_one(mod):
    assert mod.slot_name(1) == "نسخة احتياطية 1"


def test_slot_three(mod):
    assert mod.slot_name(3) == "نسخة احتياطية 3"


def test_max_slot_twelve(mod):
    assert mod.slot_name(12) == "نسخة احتياطية 12"


def test_max_slot_constant(mod):
    assert mod.MAX_SLOT == 12


def test_reject_thirteen(mod):
    with pytest.raises(mod.BackupSlotError):
        mod.slot_name(13)


def test_reject_negative(mod):
    with pytest.raises(mod.BackupSlotError):
        mod.slot_name(-1)


def test_message_mentions_range(mod):
    with pytest.raises(mod.BackupSlotError) as excinfo:
        mod.slot_name(20)
    assert "0..12" in str(excinfo.value)


def test_list_three(mod):
    assert mod.slot_list(3) == ["النسخة الرئيسية", "نسخة احتياطية 1", "نسخة احتياطية 2"]


def test_list_zero(mod):
    assert mod.slot_list(0) == []


def test_list_one(mod):
    assert mod.slot_list(1) == ["النسخة الرئيسية"]


def test_list_max(mod):
    result = mod.slot_list(13)
    assert len(result) == 13
    assert result[-1] == "نسخة احتياطية 12"


def test_reject_list_fourteen(mod):
    with pytest.raises(mod.BackupSlotError):
        mod.slot_list(14)


def test_reject_bool(mod):
    with pytest.raises(mod.BackupSlotError):
        mod.slot_name(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.BackupSlotError):
        mod.slot_name("3")


def test_error_is_value_error(mod):
    assert issubclass(mod.BackupSlotError, ValueError)
