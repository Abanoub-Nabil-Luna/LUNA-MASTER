# -*- coding: utf-8 -*-
"""اختبارات وسم قناة التحديث — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_update_channel_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_update_channel_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_channels(mod):
    assert set(mod.CHANNEL_LABELS.keys()) == {"stable", "beta", "dev"}


def test_stable_label(mod):
    assert mod.update_channel_label("stable") == "مستقر"


def test_beta_label(mod):
    assert mod.update_channel_label("beta") == "تجريبي"


def test_dev_label(mod):
    assert mod.update_channel_label("dev") == "تطويري"


def test_result_from_table_only(mod):
    for key in mod.CHANNEL_LABELS:
        assert mod.update_channel_label(key) == mod.CHANNEL_LABELS[key]


def test_reject_unknown(mod):
    with pytest.raises(mod.UpdateChannelError):
        mod.update_channel_label("nightly")


def test_unknown_message_has_code(mod):
    with pytest.raises(mod.UpdateChannelError) as excinfo:
        mod.update_channel_label("nightly")
    assert "nightly" in str(excinfo.value)


def test_reject_uppercase(mod):
    with pytest.raises(mod.UpdateChannelError):
        mod.update_channel_label("STABLE")


def test_reject_empty(mod):
    with pytest.raises(mod.UpdateChannelError):
        mod.update_channel_label("")


def test_reject_non_str(mod):
    with pytest.raises(mod.UpdateChannelError):
        mod.update_channel_label(1)


def test_reject_none(mod):
    with pytest.raises(mod.UpdateChannelError):
        mod.update_channel_label(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.UpdateChannelError, ValueError)
