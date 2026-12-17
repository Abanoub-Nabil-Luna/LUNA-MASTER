# -*- coding: utf-8 -*-
"""مخزن لقطات مزامنة محصور (في الذاكرة).

لقطة واحدة «حالية» + سجل لقطات محصور بأطواق زمنية. استرجاع
بمعرف، حذف قديم، وعدّادات. يكامل loky_link_diff (بصمات فقط هنا).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

_MAX_HISTORY = 10


def snapshot_fingerprint(items: dict[str, tuple[float, str]]) -> str:
    """بصمة لقطة كاملة: مفاتيح مرتبة + (طابع، بصمة) لكل بند."""
    canonical = json.dumps(sorted((k, round(ts, 3), fp) for k, (ts, fp) in items.items()), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


@dataclass
class StoredSnapshot:
    """لقطة مخزنة: معرف، بند → (طابع، بصمة)، طابع الإنشاء."""

    snap_id: str
    items: dict[str, tuple[float, str]]
    created_at: float
    fingerprint: str = field(default="")

    def __post_init__(self) -> None:
        if not self.fingerprint:
            self.fingerprint = snapshot_fingerprint(self.items)

    def size(self) -> int:
        return len(self.items)


class SnapshotStore:
    """مخزن لقطات: حفظ بالمعرف، سجل محصور، استرجاع ومقارنة."""

    def __init__(self, max_history: int = _MAX_HISTORY) -> None:
        if max_history <= 0:
            raise ValueError("سقف سجل غير صالح")
        self._max = max_history
        self._history: dict[str, StoredSnapshot] = {}
        self._order: list[str] = []

    def save(self, snap_id: str, items: dict[str, tuple[float, str]], now: float) -> StoredSnapshot:
        """حفظ/تحديث لقطة: المعرف المكرر يستبدل ولا يزدوج في السجل."""
        if not snap_id:
            raise ValueError("معرف لقطة فارغ")
        snap = StoredSnapshot(snap_id, dict(items), now)
        if snap_id in self._history:
            self._order.remove(snap_id)
        else:
            while len(self._order) >= self._max:
                oldest = self._order.pop(0)
                del self._history[oldest]
        self._history[snap_id] = snap
        self._order.append(snap_id)
        return snap

    def load(self, snap_id: str) -> StoredSnapshot | None:
        return self._history.get(snap_id)

    def latest(self) -> StoredSnapshot | None:
        return self._history[self._order[-1]] if self._order else None

    def find_by_fingerprint(self, fp: str) -> StoredSnapshot | None:
        for sid in reversed(self._order):
            if self._history[sid].fingerprint == fp:
                return self._history[sid]
        return None

    def delete(self, snap_id: str) -> bool:
        if snap_id not in self._history:
            return False
        del self._history[snap_id]
        self._order.remove(snap_id)
        return True

    def ids(self) -> list[str]:
        return list(self._order)

    def count(self) -> int:
        return len(self._order)
