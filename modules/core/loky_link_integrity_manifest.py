# -*- coding: utf-8 -*-
"""بيان سلامة محلي — النظام #21 (محلي فقط).

حساب بصمات حتمية لسلاسل (FNV-1a 64)، بناء بيان ملفات،
والتحقق من عدم تغيير أي إدخال. بلا مكتبات خارجية.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

FNV_OFFSET = 0xcbf29ce484222325
FNV_PRIME = 0x100000001b3
MASK64 = (1 << 64) - 1


def fnv1a64(text: str) -> str:
    """بصمة FNV-1a 64 بت نصية سداسية (حتمية عبر الأنظمة)."""
    h = FNV_OFFSET
    for b in (text or "").encode("utf-8"):
        h ^= b
        h = (h * FNV_PRIME) & MASK64
    return format(h, "016x")


def build_manifest(entries: List[Tuple[str, str]]) -> Dict[str, str]:
    """بيان: {اسم الملف: بصمة محتواه}. أسماء فارغة تُرفض."""
    manifest: Dict[str, str] = {}
    for name, content in entries:
        if not name or name in manifest:
            raise ValueError("اسم ملف فارغ أو مكرر في البيان")
        manifest[name] = fnv1a64(content)
    return manifest


def verify_manifest(manifest: Dict[str, str],
                    current: List[Tuple[str, str]]) -> Tuple[bool, List[str]]:
    """تحقق: كل ملف بنفس البصمة؟ يعيد (سليم؟، قائمة المتبدل)."""
    changed = []
    current_map = {}
    for name, content in current:
        current_map[name] = fnv1a64(content)
    for name, digest in manifest.items():
        if current_map.get(name) != digest:
            changed.append(name)
    return (len(changed) == 0), sorted(changed)


def manifest_size(manifest: Dict[str, str]) -> int:
    """عدد إدخالات البيان."""
    return len(manifest)
