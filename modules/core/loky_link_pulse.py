# -*- coding: utf-8 -*-
"""نبضة حالة الرفيق (companion pulse).

توفر لقطة حالة صغيرة يعيدها الخادم للرفيق عند /v1/companion/pulse
(المسار معرف في loky_link.py؛ هذه الوحدة تنتج الحمولة فقط — فصل
القرار عن النقل).

الحمولة: جاهزية الخادم، عدادات تخزين آمنة العرض (بدون محتوى)، وقت
آخر تفاعل لكل جهاز ممنوح. لا أسرار ولا مفاتيح ولا نصوص مستخدم في
الحمولة أبدًا.
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, List, Optional

# عمر كاش النبضة بالثواني — بعده تُعاد الحسابات (رخيصة أصلًا).
_PULSE_CACHE_SECONDS = 2.0


class CompanionPulse:
    """مولد حمولة النبضة. يعتمد حقن الوقت والعدادات — بلا I/O مباشر."""

    def __init__(self, counters_provider=None, now=time.time):
        # counters_provider: دالة تعيد dict بعدادات (يحقنها الخادم).
        self._counters = counters_provider
        self._now = now
        self._cache: Optional[Dict[str, Any]] = None
        self._cache_at = 0.0

    def payload(self, scopes_by_device: Optional[Dict[str, List[str]]] = None) -> Dict[str, Any]:
        """يبني حمولة النبضة. scopes_by_device: نطاقات كل جهاز (للعرض فقط)."""
        now = self._now()
        if self._cache is not None and (now - self._cache_at) < _PULSE_CACHE_SECONDS:
            base = dict(self._cache)
            if scopes_by_device is not None:
                base["devices"] = self._devices_view(scopes_by_device)
            return base

        counters = self._counters() if self._counters else {}
        payload = {
            "ok": True,
            "kind": "pulse",
            "ts": int(now),
            "server_ready": True,
            "counters": self._safe_counters(counters),
        }
        self._cache = payload
        self._cache_at = now
        if scopes_by_device is not None:
            payload["devices"] = self._devices_view(scopes_by_device)
        return payload

    @staticmethod
    def _safe_counters(counters: Dict[str, Any]) -> Dict[str, int]:
        """يتقبل عدادات مسماة فقط ويضمن قيمًا صحيحة غير سالبة."""
        allowed = (
            "messages_total", "voice_notes_total", "attachments_total",
            "notifications_total", "devices_paired", "errors_total",
        )
        out: Dict[str, int] = {}
        for key in allowed:
            try:
                v = int(counters.get(key, 0))
            except (TypeError, ValueError):
                v = 0
            out[key] = max(0, v)
        return out

    @staticmethod
    def _devices_view(scopes_by_device: Dict[str, List[str]]) -> List[Dict[str, Any]]:
        """عرض أجهزة آمن: معرف مجزأ + عدد النطاقات + أسماء النطاقات نفسها.

        معرف الجهاز يُجزأ لأول 8 خانات فقط — لا يعرض كامل المعرف في
        حمولة قد تُسجل أو تُشارك.
        """
        view: List[Dict[str, Any]] = []
        for device_id, scopes in (scopes_by_device or {}).items():
            did = str(device_id)
            view.append({
                "device_short": did[:8],
                "scopes_count": len(scopes or []),
                "scopes": sorted(set(scopes or [])),
            })
        view.sort(key=lambda d: d["device_short"])
        return view


def build_default_counters(root_dir: str) -> Dict[str, int]:
    """عدادات افتراضية من عدّ ملفات الفهارس (رخيص، بلا قراءة محتوى).

    لا يرمي أبدًا: أي مجلد غائب يعيد صفرًا. يستخدم عند غياب مزود العدادات.
    """
    counters = {
        "messages_total": 0, "voice_notes_total": 0, "attachments_total": 0,
        "notifications_total": 0, "devices_paired": 0, "errors_total": 0,
    }
    try:
        link_dir = os.path.join(root_dir, "data", "link")
        for name, key in (
            ("messages_index.jsonl", "messages_total"),
            ("voice_index.jsonl", "voice_notes_total"),
            ("attachments_index.jsonl", "attachments_total"),
            ("notifications.jsonl", "notifications_total"),
        ):
            path = os.path.join(link_dir, name)
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    counters[key] = sum(1 for _ in fh)
        devices_path = os.path.join(link_dir, "devices.json")
        if os.path.isfile(devices_path):
            try:
                import json
                with open(devices_path, "r", encoding="utf-8") as fh:
                    devices = json.load(fh)
                if isinstance(devices, dict):
                    counters["devices_paired"] = len(devices)
                elif isinstance(devices, list):
                    counters["devices_paired"] = len(devices)
            except Exception:
                pass
    except Exception:
        pass
    return counters
