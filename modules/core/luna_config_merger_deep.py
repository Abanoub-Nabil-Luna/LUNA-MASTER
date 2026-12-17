# -*- coding: utf-8 -*-
"""دّمج الإعدادات العميق (S-ADJ) — دمج طبقات إعدادات بقواعد معلنة.

النظام يجمع إعدادات من طبقات (افتراضي ← جهاز ← مستخدم ← جلسة)؛
هذا الدامج يدمج القواميس عمقيًا، يستبدل القوائم كوحدة واحدة، ويسجل
كل تعديل في سجل قرارات — حتمي وبلا I/O.

العقد:
- القاموس يُدمج عمقيًا؛ القائمة/القيمة البسيطة تُستبدل بالكامل.
- سجل القرارات: (مسار، من، إلى) بترتيب الدمج — لا صمت.
- طبقة ليست قاموسًا ⇒ خطأ صريح.
- الأصل لا يُعدل — كل دمج يبني نتيجة جديدة.
"""
from __future__ import annotations

from typing import Mapping

__all__ = ["MergeError", "merge_layers", "deep_merge", "merge_report"]


class MergeError(ValueError):
    """دمج إعدادات غير صالح — رسائل عربية."""


def deep_merge(base: Mapping, override: Mapping, path: str = "", decisions: "list" = None) -> "dict":
    """يدمج طبقتين عمقيًا — القوائم والقيم تُستبدل، والقرارات تُسجّل."""
    if not isinstance(base, Mapping) or not isinstance(override, Mapping):
        raise MergeError(f"الدمج يحتاج قاموسين عند {path or 'الجذر'}")
    decisions_list = decisions if decisions is not None else []
    result: "dict" = dict(base)
    for key in sorted(override):
        new_value = override[key]
        full_path = f"{path}.{key}" if path else str(key)
        if key in result and isinstance(result[key], Mapping) and isinstance(new_value, Mapping):
            result[key] = deep_merge(result[key], new_value, full_path, decisions_list)
        else:
            if key in result and result[key] != new_value:
                decisions_list.append({"path": full_path, "from": result[key], "to": new_value})
            result[key] = new_value
    return result


def merge_layers(layers: "list", drop_none: bool = False) -> "dict":
    """يدمج طبقات بالترتيب (الأولى أقدم) — None يُسقط أو يُتجاهل حسب السياسة."""
    if not isinstance(layers, (list, tuple)) or not layers:
        raise MergeError("طبقات فارغة لا تُدمج")
    for index, layer in enumerate(layers):
        if not isinstance(layer, Mapping):
            raise MergeError(f"الطبقة {index} ليست قاموسًا")
    result: "dict" = {}
    for layer in layers:
        cleaned: "dict" = {}
        for key, value in layer.items():
            if value is None and drop_none:
                continue
            cleaned[key] = value
        result = deep_merge(result, cleaned)
    return result


def merge_report(layers: "list") -> "dict":
    """يدمج ويعيد النتيجة + قرارات الاستبدال مجمعة — حتمي."""
    if not isinstance(layers, (list, tuple)) or not layers:
        raise MergeError("طبقات فارغة لا تُدمج")
    for index, layer in enumerate(layers):
        if not isinstance(layer, Mapping):
            raise MergeError(f"الطبقة {index} ليست قاموسًا")
    result: "dict" = {}
    decisions: "list" = []
    for layer in layers:
        result = deep_merge(result, layer, decisions=decisions)
    return {"merged": result, "decisions": decisions, "decision_count": len(decisions)}
