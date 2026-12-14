# -*- coding: utf-8 -*-
"""سجل عمليات خدمات الصوت المشترك — مصدر الحقيقة الوحيد للملكية داخل عملية التطبيق.

كان في VEIO مديران مستقلان لخدمات الصوت (أدوات القدرات وأدوات المحادثة)، كلٌّ منهما
يتتبع أبناءه فقط، فكان من الممكن توليد الخدمة نفسها مرتين وتتصارع على المنفذ نفسه.
هذا السجل هو المكان الوحيد الذي تُتتبَّع فيه عمليات الخدمات الحية: كل مدير يسجّل
هنا قبل التوليد ويستشيره قبل بدء أي شيء جديد.

قواعد مطبقة في الكود:
- عملية حية واحدة لكل اسم خدمة على مستوى عملية التطبيق كلها.
- المالك وحده (الواجهة التي سجّلت العملية) يحق له إزالتها من السجل.
- العملية المنتهية تُنظَّف عند أقرب استعلام — حالات صادقة فقط.
- لا shell ولا تنزيلات: هذا الملف يتتبع العمليات ولا يشغّل شيئًا أبدًا.
"""
from __future__ import annotations

import threading
from typing import Any


class VoiceServiceRegistry:
    """تتبع خيط-الآمن لعمليات خدمات الصوت الحية مع مالك لكل عملية."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._entries: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _pid_of(proc: Any):
        pid = getattr(proc, "pid", None)
        return int(pid) if isinstance(pid, int) else None

    def alive(self, service: str):
        """العملية الحية للاسم، أو None بعد تنظيف أي عملية انتهت بنفسها."""
        name = str(service)
        with self._lock:
            entry = self._entries.get(name)
            if entry is None:
                return None
            proc = entry["process"]
            if proc is not None and proc.poll() is None:
                return proc
            self._entries.pop(name, None)
            return None

    def register(self, service: str, proc: Any, owner: str) -> dict:
        """يسجّل عملية حية للاسم. إن كانت هناك عملية حية أصلًا فلا يسجل شيئًا."""
        name = str(service)
        with self._lock:
            existing = self.alive(name)
            if existing is not None:
                return {
                    "registered": False,
                    "pid": self._pid_of(existing),
                    "owner": self._entries[name]["owner"],
                }
            self._entries[name] = {"process": proc, "owner": str(owner)}
            return {"registered": True, "pid": self._pid_of(proc), "owner": str(owner)}

    def release(self, service: str, owner: str) -> bool:
        """يزيل سجل الاسم — للمالك فقط. False لو الاسم غائب أو لغيره."""
        name = str(service)
        with self._lock:
            entry = self._entries.get(name)
            if entry is None or entry["owner"] != str(owner):
                return False
            self._entries.pop(name, None)
            return True

    def owner_of(self, service: str):
        """مالك العملية الحية للاسم، أو None."""
        name = str(service)
        with self._lock:
            if self.alive(name) is None:
                return None
            return self._entries[name]["owner"]

    def snapshot(self) -> dict[str, dict[str, Any]]:
        """حالة حية لكل الاسم المسجل: {name: {pid, owner}} — بدون المنتهي."""
        with self._lock:
            out: dict[str, dict[str, Any]] = {}
            for name in list(self._entries):
                proc = self.alive(name)
                if proc is None:
                    continue
                out[name] = {"pid": self._pid_of(proc), "owner": self._entries[name]["owner"]}
            return out


REGISTRY = VoiceServiceRegistry()
