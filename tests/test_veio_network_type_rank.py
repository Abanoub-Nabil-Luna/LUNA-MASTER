# -*- coding: utf-8 -*-
"""اختبارات رتبة استقرار الشبكة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_network_type_rank.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_network_type_rank", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_types_order(mod):
    assert mod.NETWORK_TYPES == ("ethernet", "wifi", "hotspot", "cellular")


def test_ethernet_most_stable(mod):
    assert mod.network_rank("ethernet") == 0


def test_wifi_second(mod):
    assert mod.network_rank("wifi") == 1


def test_hotspot_third(mod):
    assert mod.network_rank("hotspot") == 2


def test_cellular_least_stable(mod):
    assert mod.network_rank("cellular") == 3


def test_result_index_of_type(mod):
    for t in mod.NETWORK_TYPES:
        assert mod.network_rank(t) == mod.NETWORK_TYPES.index(t)


def test_wifi_stabler_than_cellular(mod):
    assert mod.network_rank("wifi") < mod.network_rank("cellular")


def test_reject_unknown(mod):
    with pytest.raises(mod.NetworkRankError):
        mod.network_rank("satellite")


def test_unknown_message_has_type(mod):
    with pytest.raises(mod.NetworkRankError) as excinfo:
        mod.network_rank("satellite")
    assert "satellite" in str(excinfo.value)


def test_reject_uppercase(mod):
    with pytest.raises(mod.NetworkRankError):
        mod.network_rank("WIFI")


def test_reject_empty(mod):
    with pytest.raises(mod.NetworkRankError):
        mod.network_rank("")


def test_reject_non_str(mod):
    with pytest.raises(mod.NetworkRankError):
        mod.network_rank(1)


def test_error_is_value_error(mod):
    assert issubclass(mod.NetworkRankError, ValueError)
