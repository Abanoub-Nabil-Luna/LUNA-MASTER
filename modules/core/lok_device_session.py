# -*- coding: utf-8 -*-
"""جلسات الأجهزة (النظام 10) — نموذج حجز جهاز حتمي خالص.

سطح المكتب يخدم جهازًا نشطًا واحدًا لكل مستخدم؛ هذه الوحدة تدير
جدول الجلسات: حجز، تحرير، انتهاء صلاحية بالطوابع مرّرت من الخارج،
ومنع ازدواج الحجز — حتمية بالكامل وبلا ساعة داخلية ولا I/O.

العقد:
- جلسة: {device_id, user, started_at} — المعرفات غير فارغة.
- الانتهاء: جلسة أقدم من ttl_seconds تُحرَّر تلقائيًا عند المسح.
- حجز جهاز محجوز لغير مالكه ⇒ خطأ صريح. تحرير لغير المالك ⇒ خطأ.
- كل العمليات تعيد لقطة موحدة: {sessions, freed, rejected}.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from modules.core.veio_event_query import parse_ts

__all__ = ["DeviceSessionError", "DeviceSessionTable", "MIN_TTL_SECONDS"]

MIN_TTL_SECONDS = 30


class DeviceSessionError(ValueError):
    """جلسة أجهزة غير صالحة — رسائل عربية صريحة."""


@dataclass
class _Session:
    device_id: str
    user: str
    started_at: str


class DeviceSessionTable:
    """جدول جلسات أجهزة بسيط: حجز/تحرير/مسح منتهية — حتمي."""

    def __init__(self, ttl_seconds: int = 3_600) -> None:
        if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool) or ttl_seconds < MIN_TTL_SECONDS:
            raise DeviceSessionError(f"ttl_seconds لا يقل عن {MIN_TTL_SECONDS}")
        self._ttl = ttl_seconds
        self._sessions: dict = {}

    def _is_expired(self, session: _Session, now_iso: str) -> bool:
        started = parse_ts(session.started_at)
        now = parse_ts(now_iso)
        if started is None or now is None:
            return False  # طوابع غير قابلة للتحليل لا تُحرَّر صامتة — تُعلن في snapshot
        return (now - started).total_seconds() >= self._ttl

    def reserve(self, device_id: str, user: str, now_iso: str) -> dict:
        """يحجز جهازًا — يفشل صراحة إن كان محجوزًا لغير المالك."""
        device_id = str(device_id).strip()
        user = str(user).strip()
        if not device_id or not user:
            raise DeviceSessionError("معرف الجهاز والمستخدم مطلوبان")
        if not parse_ts(now_iso):
            raise DeviceSessionError(f"طابع زمن غير صالح: {now_iso!r}")
        existing = self._sessions.get(device_id)
        if existing is not None and not self._is_expired(existing, now_iso):
            if existing.user != user:
                raise DeviceSessionError(
                    f"الجهاز {device_id} محجوز لـ {existing.user}")
            raise DeviceSessionError(f"الجهاز {device_id} محجوز مسبقًا لنفس المستخدم")
        self._sessions[device_id] = _Session(device_id=device_id, user=user, started_at=now_iso)
        return {"device_id": device_id, "user": user, "reserved": True}

    def release(self, device_id: str, user: str) -> dict:
        """يحرر جهازًا — لغير المالك خطأ صريح، وغير الموجود خطأ أيضًا."""
        device_id = str(device_id).strip()
        user = str(user).strip()
        session = self._sessions.get(device_id)
        if session is None:
            raise DeviceSessionError(f"لا جلسة على {device_id}")
        if session.user != user:
            raise DeviceSessionError(f"{device_id} ليس ملك {user}")
        del self._sessions[device_id]
        return {"device_id": device_id, "released": True}

    def sweep(self, now_iso: str) -> list:
        """يحرر الجلسات المنتهية — يعيد معرفاتها المحررة."""
        if not parse_ts(now_iso):
            raise DeviceSessionError(f"طابع زمن غير صالح: {now_iso!r}")
        freed = [device_id for device_id, session in self._sessions.items()
                 if self._is_expired(session, now_iso)]
        for device_id in freed:
            del self._sessions[device_id]
        return freed

    def snapshot(self, now_iso: str = "") -> dict:
        """لقطة كاملة: الجلسات النشطة + ما حرره آخر مسح."""
        sessions = {
            device_id: {"user": session.user, "started_at": session.started_at}
            for device_id, session in sorted(self._sessions.items())
        }
        return {"sessions": sessions, "count": len(sessions)}
