# -*- coding: utf-8 -*-
"""أعلام الميزات (S-ADJ) — تقييم حتمي بالتجزئة لا بالعشوائية.

تفعيل ميزة تدريجيًا يحتاج تقسيم مستخدمين بلا عشوائية (لأن العشوائية
تُفرّق بين تشغيلين لنفس المستخدم)؛ هذه الوحدة تستخدم تجزئة ثابتة
(sha256 للعلم+المستخدم) بنسبة تدريجية معلنة + قائمة سماح صريحة.

العقد:
- علم: {name, enabled, rollout_percent 0..100, allowed_users}.
- القرار: معطّل ⇒ رفض؛ مستخدم في القائمة ⇒ سماح؛ وإلا sha256(name:user) % 100 < percent.
- التجزئة سداسية سفلية — النتيجة ثابتة عبر التشغيلات والأنظمة.
- تقييم علم غير مسجّل ⇒ خطأ صريح (لا افتراض صامت).
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Iterable, Mapping

__all__ = ["FlagsError", "FeatureFlag", "FlagRegistry"]

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")


class FlagsError(ValueError):
    """علم غير صالح — رسائل عربية صريحة."""


@dataclass(frozen=True)
class FeatureFlag:
    """علم ميزة: مفتاح تشغيل + نسبة تدريج + قائمة سماح."""

    name: str
    enabled: bool = True
    rollout_percent: int = 0
    allowed_users: tuple = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not _NAME_RE.match(self.name):
            raise FlagsError(f"اسم العلم ليس snake_case صالحًا: {self.name!r}")
        if not isinstance(self.rollout_percent, int) or isinstance(self.rollout_percent, bool):
            raise FlagsError(f"نسبة التدريج عدد صحيح: {self.rollout_percent!r}")
        if not (0 <= self.rollout_percent <= 100):
            raise FlagsError(f"نسبة التدريج خارج [0,100]: {self.rollout_percent}")
        users = tuple(str(user) for user in self.allowed_users)
        if len(users) != len(set(users)):
            raise FlagsError("قائمة السماح فيها تكرار")
        object.__setattr__(self, "allowed_users", users)


def bucket_of(flag_name: str, user: str) -> int:
    """دلو المستخدم للعلم: 0..99 ثابت — sha256 ست عشري."""
    digest = hashlib.sha256(f"{flag_name}:{user}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def _evaluate_flag(flag: FeatureFlag, user: str) -> dict:
    user_text = str(user).strip()
    if not user_text:
        raise FlagsError("معرف المستخدم مطلوب")
    if not flag.enabled:
        return {"allowed": False, "reason": "disabled", "bucket": bucket_of(flag.name, user_text)}
    if user_text in flag.allowed_users:
        return {"allowed": True, "reason": "allowlist", "bucket": bucket_of(flag.name, user_text)}
    bucket = bucket_of(flag.name, user_text)
    allowed = bucket < flag.rollout_percent
    return {"allowed": allowed, "reason": "rollout" if allowed else "bucket", "bucket": bucket}


class FlagRegistry:
    """سجل أعلام: تسجيل وقييم ولقطة — حتمي ومرتب."""

    def __init__(self, flags: Iterable = ()) -> None:
        self._flags: dict = {}
        for flag in flags:
            self.register(flag)

    def register(self, flag: object) -> None:
        if not isinstance(flag, FeatureFlag):
            raise FlagsError("العنصر ليس FeatureFlag")
        if flag.name in self._flags:
            raise FlagsError(f"علم مكرر: {flag.name}")
        self._flags[flag.name] = flag

    def evaluate(self, name: str, user: str) -> dict:
        flag = self._flags.get(str(name).strip())
        if flag is None:
            raise FlagsError(f"علم غير مسجّل: {name!r}")
        return _evaluate_flag(flag, user)

    def snapshot(self) -> dict:
        return {
            flag.name: {
                "enabled": flag.enabled,
                "rollout_percent": flag.rollout_percent,
                "allowlist": list(flag.allowed_users),
            }
            for flag in sorted(self._flags.values(), key=lambda f: f.name)
        }
