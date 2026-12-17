# -*- coding: utf-8 -*-
"""سجل أجهزة محلي — النظام #21 (رفيق VEIO، بلا شبكة).

أجهزة موثوقة بحد أقصى، بصمة مفتاح (بلا مفتاح خام)، آخر
رؤية، وإبطال يدوي. كل شيء في الذاكرة كقاموس ممرر.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

MAX_DEVICES = 8


class DeviceRegistryError(ValueError):
    """خطأ تحقق في سجل الأجهزة."""


def _clean_fingerprint(fp: str) -> str:
    """بصمة سداسية فقط بطول 64 (SHA-256 كنص)."""
    s = (fp or "").strip().lower()
    if len(s) != 64 or not all(c in "0123456789abcdef" for c in s):
        raise DeviceRegistryError("بصمة غير صالحة: يجب 64 حرفًا سداسيًا")
    return s


def register_device(registry: Dict[str, Dict[str, Any]], device_id: str,
                    fingerprint: str, label: str, seen_ts: int) -> Dict[str, Any]:
    """تسجيل جهاز جديد؛ مكرر المعرّف أو البصمة يرفع خطأ."""
    if not device_id or len(device_id) > 64:
        raise DeviceRegistryError("معرّف جهاز غير صالح")
    fp = _clean_fingerprint(fingerprint)
    if len(registry) >= MAX_DEVICES:
        raise DeviceRegistryError("بلغ السجل حده الأقصى للأجهزة")
    if device_id in registry:
        raise DeviceRegistryError("الجهاز مسجل مسبقًا")
    if any(d["fingerprint"] == fp for d in registry.values()):
        raise DeviceRegistryError("البصمة مستخدمة بجهاز آخر")
    entry = {"fingerprint": fp, "label": (label or "جهاز").strip()[:40],
             "seen_ts": int(seen_ts), "trusted": True}
    registry[device_id] = entry
    return dict(entry)


def touch_device(registry: Dict[str, Dict[str, Any]], device_id: str, seen_ts: int) -> bool:
    """تحديث آخر رؤية لجهاز موجود."""
    if device_id not in registry:
        return False
    registry[device_id]["seen_ts"] = int(seen_ts)
    return True


def revoke_device(registry: Dict[str, Dict[str, Any]], device_id: str) -> bool:
    """إبطال ثقة جهاز (يبقى مسجلًا لكن غير موثوق)."""
    if device_id not in registry:
        return False
    registry[device_id]["trusted"] = False
    return True


def trusted_ids(registry: Dict[str, Dict[str, Any]]) -> List[str]:
    """معرّفات الأجهزة الموثوقة فقط، بترتيب الإدراج."""
    return [k for k, v in registry.items() if v.get("trusted")]


def is_trusted(registry: Dict[str, Dict[str, Any]], device_id: str) -> bool:
    """هل الجهاز موثوق؟"""
    return bool(registry.get(device_id, {}).get("trusted"))
