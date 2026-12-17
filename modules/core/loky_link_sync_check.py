# -*- coding: utf-8 -*-
"""فحص تزامن المزامنة بين الرفيق والخادم المحلي.

يقارن حالة الطرفين (عدد البنود، آخر طابع، بصمة مرجعية)
ويقرأ التوصيف: متزامن/متخلف/منحرف، مع سقف انحراف صريح.
قرار محلي صرف — لا استدعاء شبكة ولا مجدول خلفي هنا.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

MAX_DRIFT_ITEMS = 50


class SyncState(Enum):
    IN_SYNC = "متزامن"
    BEHIND = "متخلف"
    DIVERGED = "منحرف"


@dataclass(frozen=True)
class SyncStatus:
    """حالة طرف واحد: عدد البنود، آخر طابع، بصمة مرجعية."""

    items_count: int
    last_modified: float
    reference_hash: str


def reference_hash_of(ids: list[str]) -> str:
    """بصمة مرجعية لقائمة معرفات مرتبة — ترتيب مهم."""
    joined = "\n".join(sorted(ids))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:32]


def compare(server: SyncStatus, device: SyncStatus) -> SyncState:
    """توصيف الحالة:
    - بصمتان متساويتان وعدد متساوٍ: متزامن.
    - فرق عددي بسيط (≤ السقف): متخلف.
    - بصمتان مختلفتان مع تساوي العدد أو فرق أكبر من السقف: منحرف.
    """
    if server.items_count < 0 or device.items_count < 0:
        raise ValueError("عدد بنود سالب")
    if server.reference_hash == device.reference_hash and server.items_count == device.items_count:
        return SyncState.IN_SYNC
    diff = abs(server.items_count - device.items_count)
    if server.reference_hash != device.reference_hash and server.items_count == device.items_count:
        return SyncState.DIVERGED
    if diff > MAX_DRIFT_ITEMS:
        return SyncState.DIVERGED
    return SyncState.BEHIND


def catch_up_plan(server: SyncStatus, device: SyncStatus) -> dict[str, int]:
    """خطة اللحاق: كم بندًا يحتاج كل طرف (0 = لا شيء)."""
    state = compare(server, device)
    if state == SyncState.IN_SYNC:
        return {"server_push": 0, "device_pull": 0}
    diff = server.items_count - device.items_count
    if diff > 0:
        return {"server_push": 0, "device_pull": diff}
    if diff < 0:
        return {"server_push": -diff, "device_pull": 0}
    # منحرف بعدد متساوٍ: تبادل كامل الاتجاهين
    return {"server_push": device.items_count, "device_pull": server.items_count}


def drift_percent(server: SyncStatus, device: SyncStatus) -> int:
    """نسبة الانحراف العددي (0-100) نسبة إلى الأكبر."""
    m = max(server.items_count, device.items_count)
    if m == 0:
        return 0
    return min(100, (abs(server.items_count - device.items_count) * 100) // m)
