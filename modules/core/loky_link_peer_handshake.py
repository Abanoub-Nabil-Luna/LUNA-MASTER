# -*- coding: utf-8 -*-
"""مصافحة نظير محلية — النظام #21 (خادم محلي ↔ رفيق، بلا شبكة خارجية).

تفاوض إصدار بنطاق مسموح وفرق صغير مقبول، تبادل قدرات،
وقرار قبول/رفض مع سبب عربي. نصوص ممررة فقط.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

MIN_VERSION = 1
MAX_VERSION = 3
MAX_VERSION_GAP = 1

KNOWN_CAPABILITIES = {
    "attachments", "voice_notes", "background_sync", "push_notify", "quiet_hours",
}


class HandshakeError(ValueError):
    """خطأ في رسالة المصافحة."""


def negotiate_version(client_v: Any, server_v: int = MAX_VERSION) -> Tuple[int, str]:
    """اختيار إصدار مشترك: أدنى مشترك مقبول.

    يعيد (الإصدار، سبب). سبب فارغ = نجاح.
    """
    try:
        cv = int(client_v)
    except (TypeError, ValueError):
        return 0, "إصدار العميل غير رقمي"
    if cv < MIN_VERSION:
        return 0, "إصدار العميل أقدم من المدعوم"
    if cv > MAX_VERSION + MAX_VERSION_GAP:
        return 0, "إصدار العميل أبعد من المدعوم"
    agreed = min(cv, server_v)
    return agreed, ""


def parse_capabilities(raw: Any) -> List[str]:
    """تنظيف قائمة قدرات: نص مفصول بفواصل أو قائمة.

    الأعلام غير المعروفة تُهمَل بصمت. المكررات تُزال.
    """
    if raw is None:
        return []
    if isinstance(raw, str):
        parts = [p.strip() for p in raw.split(",")]
    elif isinstance(raw, (list, tuple)):
        parts = [str(p).strip() for p in raw]
    else:
        raise HandshakeError("قائمة قدرات غير صالحة")
    seen: List[str] = []
    for p in parts:
        if p in KNOWN_CAPABILITIES and p not in seen:
            seen.append(p)
    return seen


def handshake(client_msg: Dict[str, Any], server_v: int = MAX_VERSION) -> Dict[str, Any]:
    """معالجة رسالة مصافحة كاملة.

    يرجع {"accepted": bool, "version": n, "capabilities": [...], "reason": "..."}.
    """
    if not isinstance(client_msg, dict):
        raise HandshakeError("رسالة غير صالحة")
    device_id = client_msg.get("device_id")
    if not device_id or len(str(device_id)) > 64:
        return {"accepted": False, "version": 0, "capabilities": [],
                "reason": "معرّف جهاز مفقود أو طويل جدًا"}
    version, why = negotiate_version(client_msg.get("version"), server_v)
    if version == 0:
        return {"accepted": False, "version": 0, "capabilities": [], "reason": why}
    caps = parse_capabilities(client_msg.get("capabilities"))
    return {"accepted": True, "version": version, "capabilities": caps, "reason": ""}
