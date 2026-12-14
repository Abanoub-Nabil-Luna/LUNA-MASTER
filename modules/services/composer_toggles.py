# -*- coding: utf-8 -*-
"""Toggles per-message (Memory / Team) for the composer.

The buttons under the composer control THIS message only: they never change
global settings, and they reset after every send. Memory off for one message
never deletes data; memory on for one message never bypasses the consent
setting that already exists. Team mode only routes the current task to the
agent-team planning path; execution still requires the explicit run
confirmation inside the team tools.
"""
from __future__ import annotations

import os


class ComposerToggles:
    """حالة الأزرار للرسالة الحالية فقط — بلا حالة عامة وبلا تخزين."""

    def __init__(self) -> None:
        self._memory_override: bool | None = None
        self._team = False

    def set_memory(self, value: bool | None) -> None:
        self._memory_override = None if value is None else bool(value)

    @property
    def memory_override(self) -> bool | None:
        return self._memory_override

    def set_team(self, value: bool) -> None:
        self._team = bool(value)

    @property
    def team(self) -> bool:
        return self._team

    @staticmethod
    def memory_enabled(override: bool | None, auto_consent: bool) -> bool:
        """إلغاء الذاكرة لرسالة واحدة لا يحذف بيانات؛ تفعيلها لا يتجاوز إعدادات المستخدم."""
        if override is None:
            return bool(auto_consent)
        return override

    def consume(self) -> tuple[bool | None, bool]:
        """اقرأ حالة الرسالة الحالية ثم صفّرها — كل زر يخص إرسالًا واحدًا فقط."""
        memory, team = self._memory_override, self._team
        self._memory_override = None
        self._team = False
        return memory, team


def count_ready_providers(key_envs: dict[str, str], env: dict[str, str] | None = None,
                          ollama_ready: bool = False) -> int:
    """عدد المزودين المُهيأين فعليًا: مفتاح موجود في البيئة أو Ollama المحلي جاهز.

    القائمة المسجلة ليست ضمان توافر؛ لا يُعلن عن مزود غير مُهيأ.
    """
    env = os.environ if env is None else env
    ready = int(bool(ollama_ready))
    for provider, env_name in (key_envs or {}).items():
        if provider == "ollama":
            continue
        if env_name and str(env.get(env_name, "") or "").strip():
            ready += 1
    return ready


def team_popup_note(ready_providers: int) -> str:
    """رسالة صادقة عن توافر الفريق: لا وعد بفريق مزودين بلا مزود مُهيأ."""
    if ready_providers <= 0:
        return "لا يوجد مزود ذكاء مُهيأ؛ فريق الوكلاء غير متاح الآن. أضف مفتاح مزود من الإعدادات أولًا."
    if ready_providers == 1:
        return ("مزود واحد مُهيأ: الفريق سيعمل بأدوار متخصصة على نفس المزود. "
                "لتفعيل مزودين متعددين أضف مفاتيح مزودات إضافية من الإعدادات.")
    return f"{ready_providers} مزودين مُهيأين: الفريق يمكن أن يوزع الأدوار بينهم حسب قدرات المسجل."


__all__ = ["ComposerToggles", "count_ready_providers", "team_popup_note"]
