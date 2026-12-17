# -*- coding: utf-8 -*-
"""مطبّع الروابط (S-ADJ) — توحيد روابط للفهرسة والمقارنة.

روابط متعددة تشير لنفس الصفحة (http/https، شرطة مائلة، حالة أحرف
النطاق، أجزاء افتراضية)؛ هذا المطبّع يوحّدها لصورة قياسية واحدة
للمقارنة الحتمية، ويرفض الروابط غير الآمنة — بلا شبكة وبلا I/O.

العقد:
- مخططات مسموحة: http/https فقط — الباقي رفض صريح.
- النطاق lowercase؛ المنفذ الافتراضي يُحذف؛ المسار يبقى كما هو إلا الشرطة الأخيرة (تُحذف إلا للجذر).
- الاستعلام يُحفظ مرتبًا بالمعلمات — الثابت (fragment) يُحذف دائمًا.
- نص بلا مخطط أو نطاق ⇒ خطأ صريح.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit

__all__ = ["UrlError", "NormalizedUrl", "normalize_url", "urls_equivalent"]


class UrlError(ValueError):
    """رابط غير قابل للتطبيع — رسائل عربية."""


@dataclass(frozen=True)
class NormalizedUrl:
    """رابط مطبّع: أجزاؤه القياسية + الصورة النصية."""

    scheme: str
    host: str
    port: int
    path: str
    query: str
    canonical: str

    def to_dict(self) -> "dict":
        return {"canonical": self.canonical, "scheme": self.scheme, "host": self.host,
                "port": self.port, "path": self.path, "query": self.query}


_DEFAULT_PORTS = {"http": 80, "https": 443}


def normalize_url(raw: str) -> NormalizedUrl:
    """يطبّع رابطًا واحدًا — فشل مبكر برسالة عربية."""
    if not isinstance(raw, str) or not raw.strip():
        raise UrlError("الرابط مطلوب")
    text = raw.strip()
    parts = urlsplit(text)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise UrlError(f"مخطط غير مسموح: {scheme or '(فارغ)'}")
    host = parts.hostname or ""
    if not host:
        raise UrlError("الرابط بلا نطاق")
    host = host.lower()
    if " " in host or ".." in host:
        raise UrlError(f"نطاق غير سليم: {host!r}")
    port = parts.port
    if port is not None and _DEFAULT_PORTS.get(scheme) == port:
        port = None
    path = parts.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    query_pairs = sorted(parse_qsl(parts.query, keep_blank_values=True))
    query = "&".join(f"{key}={value}" for key, value in query_pairs)
    port_text = f":{port}" if port else ""
    canonical = f"{scheme}://{host}{port_text}{path}"
    if query:
        canonical += f"?{query}"
    return NormalizedUrl(
        scheme=scheme, host=host, port=port or 0, path=path,
        query=query, canonical=canonical,
    )


def urls_equivalent(first: str, second: str) -> bool:
    """يقارن رابطين بعد التطبيع — استثناء يصعد كما هو."""
    return normalize_url(first).canonical == normalize_url(second).canonical


def dedupe_urls(urls: "list") -> "dict":
    """يحذف الروابط المتكافئة — يحفظ أول ظهور بالترتيب."""
    seen: "dict" = {}
    unique: "list" = []
    duplicates = 0
    for index, raw in enumerate(urls):
        canonical = normalize_url(raw).canonical
        if canonical in seen:
            duplicates += 1
        else:
            seen[canonical] = index
            unique.append(canonical)
    return {"unique": unique, "duplicates": duplicates, "kept": len(unique)}
