# -*- coding: utf-8 -*-
"""قواعد تطبيع المسارات (S-ADJ) — فواصل ونقط حتمية.

مقارنة المسارات تفشل بالاختلاف الشكلي؛ هذه القواعد توحد
الفواصل، تنضغط المضلعة، تحل النقط (.) و(..) لغويًا (بلا
نظام ملفات)، وتحفظ الجذر — بلا ساعة ولا I/O.

العقد:
- الفواصل: \\ و / كلها ⇒ /؛ المضلعة تنضغط.
- النقط: . تُحذف؛ .. يحذف الجزء السابق — في الجذر يبقى بلا
  أثر (لا يصعد فوق الجذر) ولا خطأ.
- الجذر المطلق (بداية /) يُحفظ؛ النسبي يظل نسبيًا.
- نص غير نصي/فارغ بعد التطبيع ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["PathNormalizerRules", "NormalizeError", "MAX_PATH_LEN"]


MAX_PATH_LEN = 4096


class NormalizeError(ValueError):
    """مسار تالف — رسائل عربية."""


class PathNormalizerRules:
    """قواعد تطبيع مسارات — حتمية."""

    @staticmethod
    def normalize(path: object) -> str:
        """يطبّع مسارًا: فواصل، نقط، مضلعة — حتمي."""
        if not isinstance(path, str):
            raise NormalizeError(f"المسار نص: {path!r}")
        if len(path) > MAX_PATH_LEN:
            raise NormalizeError(f"المسار أطول من {MAX_PATH_LEN}")
        if any(ord(char) < 32 for char in path):
            raise NormalizeError("المسار يحمل محارف تحكم")
        absolute = path.startswith("/") or path[:2] == "\\"
        unified = path.replace("\\", "/")
        parts = [part for part in unified.split("/") if part and part != "."]
        resolved: "list" = []
        for part in parts:
            if part == "..":
                if resolved and resolved[-1] != "..":
                    resolved.pop()
                elif not absolute:
                    resolved.append("..")
                # في الجذر: يُهمَل بلا أثر
                continue
            resolved.append(part)
        normalized = "/".join(resolved)
        if absolute:
            normalized = "/" + normalized
        if not normalized or normalized == "/":
            raise NormalizeError(f"المسار فارغ بعد التطبيع: {path!r}")
        return normalized

    @staticmethod
    def is_absolute(path: object) -> bool:
        if not isinstance(path, str):
            raise NormalizeError(f"المسار نص: {path!r}")
        return path.startswith("/") or path[:2] == "\\"

    @staticmethod
    def join(base: object, relative: object) -> str:
        """يضم نسبيًا إلى أساس (مطبّعين) — النسبي المطلق يرفض."""
        base_norm = PathNormalizerRules.normalize(base)
        relative_norm = PathNormalizerRules.normalize(relative)
        if relative_norm.startswith("/"):
            raise NormalizeError(f"الجزء الملحق نسبي: {relative!r}")
        return PathNormalizerRules.normalize(base_norm + "/" + relative_norm)
