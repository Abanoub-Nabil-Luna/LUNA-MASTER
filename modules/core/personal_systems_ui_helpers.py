# -*- coding: utf-8 -*-
"""Pure input/output safety helpers shared by personal-system UI surfaces."""
from __future__ import annotations

import json
import math
from typing import Any


def parse_numeric_json_object(raw: str, label: str) -> dict[str, float]:
    """Parse a non-empty JSON object containing only finite numeric values."""
    try:
        value = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label}: أدخل JSON صحيحًا.") from exc
    if not isinstance(value, dict) or not value:
        raise ValueError(f"{label}: المطلوب كائن غير فارغ.")

    cleaned: dict[str, float] = {}
    for key, number in value.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"{label}: أسماء الحقول يجب أن تكون نصوصًا.")
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            raise ValueError(f"{label}: كل القيم يجب أن تكون أرقامًا.")
        finite = float(number)
        if not math.isfinite(finite):
            raise ValueError(f"{label}: الأرقام يجب أن تكون محدودة وليست NaN أو Infinity.")
        clean_key = key.strip()
        if clean_key in cleaned:
            raise ValueError(f"{label}: اسم معيار مكرر بعد إزالة المسافات: {clean_key}")
        cleaned[clean_key] = finite
    return cleaned


def spreadsheet_safe_text(value: Any) -> str:
    """Neutralize formula prefixes in user-controlled CSV text cells."""
    text = str(value if value is not None else "")
    probe = text.lstrip(" \t\r\n")
    if probe.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text
