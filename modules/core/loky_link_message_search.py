# -*- coding: utf-8 -*-
"""بحث نصي في الرسائل للنظام #21 (محلي فقط، بلا شبكة).

دعم: مطابقة حرفية، تجاهل حالة الأحرف اللاتينية، عدة كلمات
(يجب أن توجد جميعها)، إبراز مقاطع، وحد أقصى للنتائج.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def _normalize(text: str) -> str:
    return (text or "").casefold().strip()


def search_messages(messages: List[Dict[str, Any]], query: str,
                    limit: int = 50) -> List[Dict[str, Any]]:
    """إرجاع رسائل مطابقة: كل كلمات الاستعلام موجودة في النص.

    كل نتيجة تحمل معرّف الرسالة ونصها الأصلي. limit<=0 يعيد [].
    """
    if limit <= 0:
        return []
    terms = [_normalize(t) for t in (query or "").split() if t.strip()]
    if not terms:
        return []
    hits = []
    for msg in messages:
        body = _normalize(str(msg.get("text", "")))
        if not body:
            continue
        if all(t in body for t in terms):
            hits.append({"id": msg.get("id"), "text": msg.get("text", "")})
            if len(hits) >= limit:
                break
    return hits


def highlight(text: str, query: str, mark: str = "[") -> Optional[str]:
    """وضع علامات حول أول ظهور لكل كلمة استعلام.

    علامة الفتح من mark والإغلاق ] دائمًا. لا مطابقة تعيد None.
    """
    terms = [t for t in _normalize(query).split() if t]
    if not terms or not text:
        return None
    out = text
    for term in terms:
        idx = _normalize(out).find(term)
        if idx >= 0:
            out = out[:idx] + mark + out[idx:idx + len(term)] + "]" + out[idx + len(term):]
    return out


def count_matches(messages: List[Dict[str, Any]], query: str) -> int:
    """عدد الرسائل المطابقة دون حد أقصى."""
    return len(search_messages(messages, query, limit=10 ** 9))
