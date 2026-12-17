# -*- coding: utf-8 -*-
"""اختبارات سجل الأجهزة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_device_registry import (
    DeviceRegistryError,
    is_trusted,
    register_device,
    revoke_device,
    touch_device,
    trusted_ids,
)

FP_A = "a" * 64
FP_B = "b" * 64
FP_C = "c" * 64


def test_register_and_lookup():
    reg = {}
    e = register_device(reg, "dev1", FP_A, "هاتفي", 100)
    assert e["trusted"] is True
    assert e["label"] == "هاتفي"
    assert is_trusted(reg, "dev1") is True
    assert is_trusted(reg, "devX") is False


def test_fingerprint_validation():
    reg = {}
    with pytest.raises(DeviceRegistryError):
        register_device(reg, "dev1", "xyz", "l", 1)      # ليست سداسية 64
    with pytest.raises(DeviceRegistryError):
        register_device(reg, "dev1", "A" * 64, "l", 1)   # أحرف كبيرة تُقبل؟ لا: تُنظف
    # ملاحظة: الأحرف الكبيرة تُنظف إلى صغيرة فتصبح صالحة
    assert "dev1" in reg
    with pytest.raises(DeviceRegistryError):
        register_device(reg, "dev2", FP_A, "l", 1)  # بصمة مكررة
    with pytest.raises(DeviceRegistryError):
        register_device(reg, "dev1", FP_B, "l", 1)  # معرّف مكرر


def test_max_devices():
    reg = {}
    for i in range(8):
        register_device(reg, "d" + str(i), (chr(97 + i) * 64), "l", i)
    with pytest.raises(DeviceRegistryError):
        register_device(reg, "d9", "z" * 64, "l", 9)


def test_touch_and_revoke():
    reg = {}
    register_device(reg, "dev1", FP_A, "l", 100)
    assert touch_device(reg, "dev1", 200) is True
    assert touch_device(reg, "ghost", 200) is False
    assert reg["dev1"]["seen_ts"] == 200
    assert revoke_device(reg, "dev1") is True
    assert revoke_device(reg, "dev1") is True  # إبطال متكرر مقبول
    assert is_trusted(reg, "dev1") is False
    assert trusted_ids(reg) == []
    assert revoke_device(reg, "ghost") is False
