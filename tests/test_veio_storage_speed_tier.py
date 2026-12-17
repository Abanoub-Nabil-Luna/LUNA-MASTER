# -*- coding: utf-8 -*-
"""اختبارات veio_storage_speed_tier — عقد تصنيف التخزين محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_storage_speed_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_storage_speed_tier", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_tier_nvme4(mod):
    assert mod.storage_speed_tier(3500) == "NVMe PCIe 4.0"
    assert mod.storage_speed_tier(7100) == "NVMe PCIe 4.0"


def test_tier_nvme3(mod):
    assert mod.storage_speed_tier(3499.9) == "NVMe PCIe 3.0"
    assert mod.storage_speed_tier(1500) == "NVMe PCIe 3.0"


def test_tier_sata(mod):
    assert mod.storage_speed_tier(1499) == "SATA SSD"
    assert mod.storage_speed_tier(500) == "SATA SSD"


def test_tier_hdd7200(mod):
    assert mod.storage_speed_tier(499) == "HDD 7200"
    assert mod.storage_speed_tier(100) == "HDD 7200"


def test_tier_hdd5400(mod):
    assert mod.storage_speed_tier(99.9) == "HDD 5400"
    assert mod.storage_speed_tier(40) == "HDD 5400"


def test_tier_below_minimum(mod):
    assert mod.storage_speed_tier(39.9) == "دون الحد الأدنى"
    assert mod.storage_speed_tier(0) == "دون الحد الأدنى"


def test_meets_baseline_default(mod):
    assert mod.meets_baseline(500) is True
    assert mod.meets_baseline(499.9) is False


def test_meets_baseline_custom(mod):
    assert mod.meets_baseline(120, 100) is True
    assert mod.meets_baseline(90, 100) is False


def test_negative_rejected(mod):
    with pytest.raises(mod.StorageSpeedTierError) as ei:
        mod.storage_speed_tier(-1)
    assert "سالبة" in str(ei.value)


def test_bool_rejected(mod):
    with pytest.raises(mod.StorageSpeedTierError):
        mod.storage_speed_tier(True)


def test_non_numeric_rejected(mod):
    for bad in ("500", None, [500], {"s": 500}):
        with pytest.raises(mod.StorageSpeedTierError):
            mod.storage_speed_tier(bad)


def test_nan_inf_rejected(mod):
    for bad in (float("nan"), float("inf")):
        with pytest.raises(mod.StorageSpeedTierError):
            mod.storage_speed_tier(bad)
