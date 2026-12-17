"""luna_http_headers — تحليل وتنسيق ترويسات HTTP.

أسماء قياسية، قيم مفصولة، وذات صلة بالكاش. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

TOKEN_RE = _re.compile("^[" + chr(96) + "!#$%&'*+\\-.^_|~0-9A-Za-z]+$")
_CANONICAL = {
    "content-type": "Content-Type",
    "content-length": "Content-Length",
    "cache-control": "Cache-Control",
    "user-agent": "User-Agent",
    "accept": "Accept",
    "authorization": "Authorization",
    "etag": "ETag",
    "if-none-match": "If-None-Match",
    "last-modified": "Last-Modified",
    "content-encoding": "Content-Encoding",
    "set-cookie": "Set-Cookie",
    "x-requested-with": "X-Requested-With",
}


def canonical_name(name):
    "يكتب اسم الترويسة بصيغته القياسية."
    key = str(name or "").strip().lower()
    if key in _CANONICAL:
        return _CANONICAL[key]
    return "-".join(part.capitalize() for part in key.split("-") if part)


def is_valid_token(name):
    "هل اسم ترويسة صالح؟"
    return bool(TOKEN_RE.match(str(name or "")))


def parse_headers(text):
    "يحلل نص ترويسات إلى قاموس بقوائم."
    headers = {}
    for line in str(text or "").splitlines():
        line = line.rstrip("\r")
        if not line.strip():
            continue
        if line[:1] in (" ", "\t"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        name = canonical_name(key)
        headers.setdefault(name, []).append(value.strip())
    return headers


def format_headers(headers):
    "ينسق قاموسًا (قيم قوائم أو نصوص) إلى نص."
    lines = []
    for key, values in headers.items():
        values = values if isinstance(values, list) else [values]
        for value in values:
            lines.append(canonical_name(key) + ": " + str(value))
    return "\n".join(lines)


def get_first(headers, name, default=None):
    "أول قيمة لترويسة."
    values = headers.get(canonical_name(name))
    if not values:
        return default
    return values[0]


def join_values(headers, name, sep=", "):
    "يدمج قيم ترويسة متعددة."
    values = headers.get(canonical_name(name), [])
    return sep.join(values)


def parse_cache_control(value):
    "يفكك Cache-Control إلى توجيهات."
    directives = {}
    for part in str(value or "").split(","):
        part = part.strip()
        if not part:
            continue
        key, sep, val = part.partition("=")
        directives[key.strip().lower()] = val.strip().strip('"') if sep else True
    return directives


def cacheable(headers):
    "هل الاستجابة قابلة للتخزين المؤقت تقديريًا؟"
    cc = parse_cache_control(get_first(headers, "Cache-Control", "") or "")
    if cc.get("no-store"):
        return False
    if cc.get("private"):
        return False
    status_hint = headers.get("_status", ["200"])[0]
    return str(status_hint).startswith(("2", "3"))


def max_age_seconds(headers, default=0):
    "max-age من Cache-Control أو 0."
    cc = parse_cache_control(get_first(headers, "Cache-Control", "") or "")
    value = cc.get("max-age")
    if value is True or value is None:
        return default
    try:
        return max(0, int(float(value)))
    except ValueError:
        return default


def content_type(headers):
    "نوع المحتوى بلا معاملات."
    value = get_first(headers, "Content-Type", "")
    return str(value or "").split(";")[0].strip().lower()


def charset(headers, default="utf-8"):
    "ترميز من Content-Type."
    value = get_first(headers, "Content-Type", "")
    match = _re.search(r"charset=([\w\-]+)", str(value or ""))
    return match.group(1) if match else default


def parse_link_header(value):
    "يفكك Link: </next>; rel=next."
    links = []
    for part in _re.findall(r"<([^>]+)>\s*;([^,]*)", str(value or "")):
        url, params_text = part
        params = {}
        for param in params_text.split(";"):
            k, sep, v = param.partition("=")
            if sep:
                params[k.strip()] = v.strip().strip('"')
        links.append({"url": url, "params": params})
    return links


__all__ = [
    "canonical_name", "is_valid_token", "parse_headers", "format_headers",
    "get_first", "join_values", "parse_cache_control", "cacheable",
    "max_age_seconds", "content_type", "charset", "parse_link_header",
]
