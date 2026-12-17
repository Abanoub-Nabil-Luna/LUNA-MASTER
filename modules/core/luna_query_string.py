"""luna_query_string — تحليل وبناء سلاسل استعلام URL بدون urllib.parse.

يدعم التكرار (المفاتيح متعددة القيم)، الترميز/فك الترميز، والتحويل.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_SAFE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~"


def percent_encode(text, safe=_SAFE, space_plus=False):
    "يرمز نصًا بنسبة مئوية مع أبجدية آمنة قابلة للتعديل."
    out = []
    data = str(text or "").encode("utf-8")
    for byte in data:
        ch = chr(byte)
        if ch in safe:
            out.append(ch)
        elif ch == " " and space_plus:
            out.append("+")
        else:
            out.append("%" + format(byte, "02X").upper())
    return "".join(out)


def percent_decode(text, plus_space=True):
    "يفك ترميز النسبة المئوية مع + كمسافة اختياريًا."
    data = str(text or "")
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        ch = data[i]
        if ch == "%" and i + 2 < n + 1 and i + 2 <= n - 1 + 1 and i + 2 < n + 1:
            hex_pair = data[i + 1:i + 3]
            if len(hex_pair) == 2 and all(c in "0123456789abcdefABCDEF" for c in hex_pair):
                out.append(int(hex_pair, 16))
                i += 3
                continue
            out.append(ord(ch))
            i += 1
        elif ch == "+" and plus_space:
            out.append(32)
            i += 1
        else:
            out.extend(ch.encode("utf-8"))
            i += 1
    return out.decode("utf-8", errors="replace")


def parse_qs(text):
    "يحلل سلسلة استعلام إلى قاموس: قيمة واحدة أو قائمة عند التكرار."
    result = {}
    text = str(text or "").strip()
    if text.startswith("?"):
        text = text[1:]
    if not text:
        return result
    for pair in text.split("&"):
        if not pair:
            continue
        key, _, value = pair.partition("=")
        key = percent_decode(key)
        value = percent_decode(value)
        if key not in result:
            result[key] = value
        elif isinstance(result[key], list):
            result[key].append(value)
        else:
            result[key] = [result[key], value]
    return result


def parse_qs_flat(text):
    "نفس parse_qs لكن كل القيم قوائم دائمًا."
    result = {}
    for key, value in parse_qs(text).items():
        result[key] = value if isinstance(value, list) else [value]
    return result


def build_qs(mapping, sort_keys=False):
    "يبني سلسلة استعلام من قاموس (قيم مفردة أو قوائم) بلا علامة ?."
    pairs = []
    keys = sorted(mapping) if sort_keys else list(mapping)
    for key in keys:
        value = mapping[key]
        values = value if isinstance(value, (list, tuple)) else [value]
        for item in values:
            if item is None:
                pairs.append(percent_encode(str(key)) + "=")
            elif item is True:
                pairs.append(percent_encode(str(key)) + "=true")
            elif item is False:
                pairs.append(percent_encode(str(key)) + "=false")
            else:
                pairs.append(percent_encode(str(key)) + "=" + percent_encode(str(item), space_plus=True))
    return "&".join(pairs)


def add_param(text, key, value):
    "يضيف معاملًا إلى سلسلة قائمة أو نص URL كامل."
    base = str(text or "")
    separator = "&" if ("?" in base and not base.rstrip().endswith("?")) else "?"
    addition = build_qs({key: value})
    if not base:
        return "?" + addition
    return base + separator + addition


def remove_param(text, key):
    "يزيل كل تكرارات مفتاح من سلسلة أو URL."
    base = str(text or "")
    if "?" in base:
        head, _, qs = base.partition("?")
    else:
        head, qs = base, ""
    kept = []
    for pair in qs.split("&"):
        if not pair:
            continue
        k, _, _v = pair.partition("=")
        if percent_decode(k) == key:
            continue
        kept.append(pair)
    if not head and not kept:
        return ""
    if not qs and head:
        return head
    return head + ("?" + "&".join(kept) if kept else "")


def get_param(text, key, default=None):
    "يرجع أول قيمة لمفتاح."
    values = parse_qs(text).get(key)
    if values is None:
        return default
    if isinstance(values, list):
        return values[0]
    return values


__all__ = [
    "percent_encode", "percent_decode", "parse_qs", "parse_qs_flat",
    "build_qs", "add_param", "remove_param", "get_param",
]
