# -*- coding: utf-8 -*-
"""اختبارات وسم انتظار الطابور — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_queue_wait_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_queue_wait_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_labels(mod):
    assert mod.QUEUE_WAIT_LABELS == ("فوري", "قصير", "متوسط", "طويل")


def test_zero_immediate(mod):
    assert mod.queue_wait_label(0) == "فوري"


def test_four_immediate(mod):
    assert mod.queue_wait_label(4) == "فوري"


def test_five_short(mod):
    assert mod.queue_wait_label(5) == "قصير"


def test_twenty_nine_short(mod):
    assert mod.queue_wait_label(29) == "قصير"


def test_thirty_medium(mod):
    assert mod.queue_wait_label(30) == "متوسط"


def test_one_nineteen_medium(mod):
    assert mod.queue_wait_label(119) == "متوسط"


def test_one_twenty_long(mod):
    assert mod.queue_wait_label(120) == "طويل"


def test_result_from_labels_only(mod):
    for s in (0, 3, 10, 60, 500):
        assert mod.queue_wait_label(s) in mod.QUEUE_WAIT_LABELS


def test_reject_negative(mod):
    with pytest.raises(mod.QueueWaitError):
        mod.queue_wait_label(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.QueueWaitError):
        mod.queue_wait_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.QueueWaitError):
        mod.queue_wait_label(10.5)


def test_reject_str(mod):
    with pytest.raises(mod.QueueWaitError):
        mod.queue_wait_label("10")


def test_error_is_value_error(mod):
    assert issubclass(mod.QueueWaitError, ValueError)
