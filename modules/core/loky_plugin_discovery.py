# -*- coding: utf-8 -*-
"""اكتشاف إضافات VEIO (النظام 25) — فحص تصريحات وتواقيع قبل التفعيل.

الخطوة الموثقة للنظام 25: «تكامل الإضافات باكتشاف تلقائي وإعدادات آمنة».
هذه الوحدة قلب الاكتشاف الخالص: تجمع تصريحات إضافات، تتحقق من بنية
التصريح وحدود الأذونات، وتطابق بصمات التواقيع مع السجل المسموح،
وتنتج خطة تفعيل آمنة (رفض/تعليق/قبول) بأسباب معلنة — بلا I/O.

العقد:
- التصريح manifest: {id, version, entry, permissions[], signature}.
- الأذونات المسموحة اسميًا: fs_read, fs_write, net, shell, secrets_read،
  وطلب shell أو secrets_read دون توقيع صالح = رفض حتمي.
- version بصيغة major.minor.patch؛ رفض غير القياسي.
- القبول يمر من: بنية سليمة + أذونات معروفة + توقيع مطابق للسجل.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = [
    "KNOWN_PERMISSIONS",
    "PRIVILEGED_PERMISSIONS",
    "DiscoveryVerdict",
    "PluginDiscoverer",
    "parse_version",
]

KNOWN_PERMISSIONS = ("fs_read", "fs_write", "net", "shell", "secrets_read")
PRIVILEGED_PERMISSIONS = ("shell", "secrets_read")
_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


class ManifestError(ValueError):
    """تصريح غير صالح — سبب نصي لعرضه في لوحة الإضافات."""


def parse_version(text: str) -> tuple[int, int, int]:
    """يحلل إصدار major.minor.patch — يرفع ManifestError عند غير القياسي."""
    match = _VERSION_RE.match(str(text).strip())
    if match is None:
        raise ManifestError(f"إصدار خارج major.minor.patch: {text!r}")
    return tuple(int(part) for part in match.groups())


@dataclass(frozen=True)
class DiscoveryVerdict:
    """حكم اكتشاف لإضافة واحدة: قَبول/تعليق/رفض بأسباب قابلة للعرض."""

    plugin_id: str
    action: str            # accept | quarantine | reject
    reasons: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return self.action == "accept"


class PluginDiscoverer:
    """مكتشف إضافات: يطابق التصريحات مع سجل التواقيع المسموح.

    خريطة التواقيع: {plugin_id: fingerprint_hex} كما يديرها
    loky_plugin_signatures؛ الاكتشاف لا يحسب البصمات — يطابق فقط،
    والحساب الفعلي في وحدة التواقيع نفسها (فصل أدوات صريح).
    """

    def __init__(self, trusted_signatures: Mapping[str, str] | None = None) -> None:
        self._trusted: dict[str, str] = {
            str(k).strip(): str(v).strip().lower()
            for k, v in (trusted_signatures or {}).items()
        }

    def add_trusted(self, plugin_id: str, fingerprint: str) -> None:
        """تسجيل توثيق يدوي موثق — قرار المالك لا اكتشاف صامت."""
        plugin_id = str(plugin_id).strip()
        fingerprint = str(fingerprint).strip().lower()
        if not plugin_id or not fingerprint:
            raise ManifestError("معرف وبصمة مطلوبان")
        self._trusted[plugin_id] = fingerprint

    def _structural_problems(self, manifest: Mapping) -> list[str]:
        problems: list[str] = []
        plugin_id = str(manifest.get("id", "")).strip()
        if not re.match(r"^[a-z][a-z0-9_-]{1,47}$", plugin_id):
            problems.append(f"معرف إضافة غير قياسي: {plugin_id!r}")
        try:
            parse_version(manifest.get("version", ""))
        except ManifestError as exc:
            problems.append(str(exc))
        entry = str(manifest.get("entry", "")).strip()
        if not entry or entry.startswith("/") or ".." in entry:
            problems.append(f"نقطة دخول غير آمنة: {entry!r}")
        permissions = manifest.get("permissions", [])
        if not isinstance(permissions, list):
            problems.append("permissions ليست قائمة")
        else:
            for permission in permissions:
                if permission not in KNOWN_PERMISSIONS:
                    problems.append(f"إذن غير معروف: {permission!r}")
        signature = str(manifest.get("signature", "")).strip()
        if not signature:
            problems.append("توقيع مفقود")
        return problems

    def inspect(self, manifest: Mapping) -> DiscoveryVerdict:
        """يحكم على تصريح واحد: بنية → أذونات → تواقيع، بأولوية الرفض."""
        plugin_id = str(manifest.get("id", "")).strip()
        reasons: list[str] = self._structural_problems(manifest)
        if reasons:
            return DiscoveryVerdict(plugin_id=plugin_id, action="reject",
                                    reasons=tuple(reasons))
        permissions = [str(p) for p in manifest.get("permissions", [])]
        privileged = [p for p in permissions if p in PRIVILEGED_PERMISSIONS]
        signature = str(manifest.get("signature", "")).strip().lower()
        trusted = self._trusted.get(plugin_id)
        if trusted is None:
            reasons.append("لا توثيق مسجل لهذه الإضافة")
            if privileged:
                reasons.append(f"أذونات مميزة تمنع القبول الصامت: {privileged}")
                return DiscoveryVerdict(plugin_id=plugin_id, action="reject",
                                        reasons=tuple(reasons))
            return DiscoveryVerdict(plugin_id=plugin_id, action="quarantine",
                                    reasons=tuple(reasons))
        if signature != trusted:
            reasons.append("البصمة لا تطابق التوثيق المسجل")
            return DiscoveryVerdict(plugin_id=plugin_id, action="reject",
                                    reasons=tuple(reasons))
        return DiscoveryVerdict(plugin_id=plugin_id, action="accept", reasons=())

    def discover(self, manifests: Iterable[Mapping]) -> dict:
        """اكتشاف دفعة: تقرير مفروز (قبول/تعليق/رفض) بعدّادات شفافة."""
        accepted: list[DiscoveryVerdict] = []
        quarantined: list[DiscoveryVerdict] = []
        rejected: list[DiscoveryVerdict] = []
        for manifest in manifests:
            verdict = self.inspect(manifest)
            if verdict.action == "accept":
                accepted.append(verdict)
            elif verdict.action == "quarantine":
                quarantined.append(verdict)
            else:
                rejected.append(verdict)
        key = lambda verdict: verdict.plugin_id
        return {
            "accepted": sorted(accepted, key=key),
            "quarantined": sorted(quarantined, key=key),
            "rejected": sorted(rejected, key=key),
            "counts": {"accept": len(accepted), "quarantine": len(quarantined),
                       "reject": len(rejected)},
        }
