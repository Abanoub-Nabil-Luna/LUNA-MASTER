"""Catalog feature: LOKY-082 (الأوامر المركبة الطبيعية).

تفكيك أمر طبيعي مركب إلى أوامر فرعية متسلسلة على الروابط العربية
(و، ثم، بعدين، وبعدها) مع احترام علامات التنصيص: ما بين قوسين لا يُفكَّك.
منطق Python خالص — تحليل قواعدي محدود معلن، لا فهم لغوي كامل.
"""
from __future__ import annotations

FEATURE_ID = "LOKY-082"
FEATURE_NAME = "الأوامر المركبة الطبيعية"

CONNECTORS = (" ثم ", " وبعدها ", " بعدين ", " و ")
SENTINEL = "\x00"


def split_compound(text) -> list:
    """تفكيك خارج التنصيص فقط — يعيد قائمة أوامر فرعية نظيفة (قد تكون فارغة)."""
    s = str(text or "")
    out = []
    quote = None
    i = 0
    while i < len(s):
        ch = s[i]
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
            i += 1
            continue
        matched = None
        for conn in CONNECTORS:
            if s.startswith(conn, i):
                matched = conn
                break
        if matched:
            out.append(SENTINEL)
            i += len(matched)
        else:
            out.append(ch)
            i += 1
    parts = [p.strip() for p in "".join(out).split(SENTINEL)]
    return [p for p in parts if p]


__all__ = ["CONNECTORS", "FEATURE_ID", "FEATURE_NAME", "split_compound"]
