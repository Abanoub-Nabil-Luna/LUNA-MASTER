"""luna_url_params — بناء وتحليل معاملات الاستعلام في الروابط.

encodeURIComponent مبسّط وقراءة المعاملات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def percent_encode(text, safe=""):
    "ترميز نسبّي مبسّط لقيم الاستعلام."
    out = []
    for byte in str(text or "").encode("utf-8"):
        ch = chr(byte)
        if ch.isalnum() or ch in "-._~" + safe:
            out.append(ch)
        else:
            out.append("%" + format(byte, "02X"))
    return "".join(out)


def percent_decode(text):
    "فك الترميز النسّبي مع دعم + كمسافة."
    text = str(text or "").replace("+", " ")
    out = bytearray()
    index = 0
    while index < len(text):
        ch = text[index]
        if ch == "%" and index + 2 < len(text) + 1 and _re.match(r"[0-9A-Fa-f]{2}", text[index + 1:index + 3] or ""):
            out.append(int(text[index + 1:index + 3], 16))
            index += 3
        else:
            out.extend(ch.encode("utf-8"))
            index += 1
    return out.decode("utf-8", errors="replace")


def build_query(params, sort=False):
    "يبني نص استعلام من قاموس (قيم نصية أو قوائم)."
    items = []
    for key, value in params.items():
        values = value if isinstance(value, list) else [value]
        for value_item in values:
            items.append((str(key), str(value_item)))
    if sort:
        items.sort()
    return "&".join(percent_encode(k) + "=" + percent_encode(v) for k, v in items)


def build_url(base, params=None):
    "يربط أساسًا باستعلام."
    url = str(base or "")
    query = build_query(params or {})
    if not query:
        return url
    return url + ("&" if "?" in url else "?") + query


def parse_query(query):
    "يحلل نص استعلام إلى قاموس بقوائم."
    result = {}
    for part in str(query or "").split("&"):
        if not part:
            continue
        key, sep, value = part.partition("=")
        key = percent_decode(key)
        value = percent_decode(value) if sep else ""
        result.setdefault(key, []).append(value)
    return result


def parse_url(url):
    "يحلل رابطًا إلى مكوناته."
    match = _re.match(
        r"^((?P<scheme>[a-zA-Z][a-zA-Z0-9+.\-]*):)?"
        r"(//(?P<host>[^/?#]*))?"
        r"(?P<path>[^?#]*)"
        r"(\?(?P<query>[^#]*))?"
        r"(#(?P<fragment>.*))?$",
        str(url or ""),
    )
    if not match:
        raise ValueError("bad url: " + str(url))
    return {
        "scheme": match.group("scheme") or "",
        "host": match.group("host") or "",
        "path": match.group("path") or "",
        "query": match.group("query") or "",
        "fragment": match.group("fragment") or "",
    }


def get_param(url, key, default=None):
    "أول قيمة لمعامل في رابط."
    parsed = parse_url(url)
    values = parse_query(parsed["query"]).get(key)
    return values[0] if values else default


def has_param(url, key):
    "هل المعامل موجود؟"
    return key in parse_query(parse_url(url)["query"])


def remove_params(url, keys):
    "يحذف معاملات من رابط."
    keys = set(keys)
    parsed = parse_url(url)
    kept = {k: v for k, v in parse_query(parsed["query"]).items() if k not in keys}
    out = parsed["scheme"] + ("://" + parsed["host"] if parsed["host"] else "")
    out += parsed["path"]
    if kept:
        out += "?" + build_query(kept)
    if parsed["fragment"]:
        out += "#" + parsed["fragment"]
    return out


def fragment_of(url):
    "يرجع الهاش (fragment) من رابط."
    return parse_url(url)["fragment"]


__all__ = [
    "percent_encode", "percent_decode", "build_query", "build_url",
    "parse_query", "parse_url", "get_param", "has_param",
    "remove_params", "fragment_of",
]
