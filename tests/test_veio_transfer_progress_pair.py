# -*- coding: utf-8 -*-
"""اختبارات زوج التقدم (veio_transfer_progress_pair) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_transfer_progress_pair.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_transfer_progress_pair", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_tolerance_value(mod):
    assert mod.SYNC_TOLERANCE == 5


def test_completed(mod):
    verdict = mod.transfer_pair_verdict(100, 100)
    assert verdict["status"] == "مكتمل"
    assert verdict["gap"] == 0


def test_in_sync(mod):
    verdict = mod.transfer_pair_verdict(50, 53)
    assert verdict["status"] == "متوافق"
    assert verdict["gap"] == 3


def test_tolerance_boundary_equal(mod):
    assert mod.transfer_pair_verdict(50, 55)["status"] == "متوافق"


def test_diverged_just_over(mod):
    assert mod.transfer_pair_verdict(50, 56)["status"] == "متباعد"


def test_diverged_large(mod):
    assert mod.transfer_pair_verdict(50, 90)["status"] == "متباعد"


def test_zero_both(mod):
    assert mod.transfer_pair_verdict(0, 0)["status"] == "متوافق"


def test_completed_not_required_equal_gaps(mod):
    assert mod.transfer_pair_verdict(100, 99)["status"] == "متوافق"


def test_verdict_keys(mod):
    verdict = mod.transfer_pair_verdict(10, 10)
    assert set(verdict.keys()) == {"status", "gap"}


def test_status_from_three_only(mod):
    statuses = {"مكتمل", "متوافق", "متباعد"}
    for pair in ((0, 0), (30, 32), (10, 80), (100, 100)):
        assert mod.transfer_pair_verdict(*pair)["status"] in statuses


def test_reject_negative_sender(mod):
    with pytest.raises(mod.TransferPairError):
        mod.transfer_pair_verdict(-1, 50)


def test_reject_over_hundred_receiver(mod):
    with pytest.raises(mod.TransferPairError):
        mod.transfer_pair_verdict(50, 101)


def test_reject_bool(mod):
    with pytest.raises(mod.TransferPairError):
        mod.transfer_pair_verdict(True, 50)


def test_reject_non_number(mod):
    with pytest.raises(mod.TransferPairError):
        mod.transfer_pair_verdict("50", 50)


def test_error_is_value_error(mod):
    assert issubclass(mod.TransferPairError, ValueError)
