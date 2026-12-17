"""luna_cookie_jar — إدارة كوكيز HTTP: تحليل وتسلسل وانتهاء.

Set-Cookie وCookie مع مسارات ونطاقات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import time as _time


def parse_set_cookie(value, default_domain="localhost"):
    "يحلل ترويسة Set-Cookie إلى قاموس."
    parts = str(value or "").split(";")
    if not parts or "=" not in parts[0]:
        raise ValueError("invalid Set-Cookie: " + str(value))
    name, _, first = parts[0].partition("=")
    cookie = {
        "name": name.strip(),
        "value": first.strip(),
        "domain": default_domain,
        "path": "/",
        "secure": False,
        "http_only": False,
        "expires": None,
        "max_age": None,
    }
    for attribute in parts[1:]:
        key, sep, val = attribute.partition("=")
        key = key.strip().lower()
        val = val.strip()
        if key == "domain":
            cookie["domain"] = val.lstrip(".").lower()
        elif key == "path":
            cookie["path"] = val or "/"
        elif key == "secure":
            cookie["secure"] = True
        elif key == "httponly":
            cookie["http_only"] = True
        elif key == "max-age":
            try:
                cookie["max_age"] = int(val)
            except ValueError:
                pass
        elif key == "expires":
            cookie["expires"] = val
    return cookie


def format_cookie_header(cookies):
    "يبني ترويسة Cookie من قائمة أو قاموس."
    if isinstance(cookies, dict):
        cookies = [{"name": k, "value": v} for k, v in cookies.items()]
    pairs = []
    for cookie in cookies:
        name = cookie.get("name")
        if not name:
            continue
        pairs.append(str(name) + "=" + str(cookie.get("value", "")))
    return "; ".join(pairs)


def format_set_cookie(cookie):
    "يبني ترويسة Set-Cookie من قاموس."
    text = str(cookie["name"]) + "=" + str(cookie.get("value", ""))
    if cookie.get("domain"):
        text += "; Domain=" + str(cookie["domain"])
    if cookie.get("path"):
        text += "; Path=" + str(cookie["path"])
    if cookie.get("max_age") is not None:
        text += "; Max-Age=" + str(int(cookie["max_age"]))
    if cookie.get("expires"):
        text += "; Expires=" + str(cookie["expires"])
    if cookie.get("secure"):
        text += "; Secure"
    if cookie.get("http_only"):
        text += "; HttpOnly"
    return text


def is_expired(cookie, now=None):
    "هل انتهت صلاحية الكوكي (بـ max-age)؟"
    max_age = cookie.get("max_age")
    if max_age is None:
        return False
    if max_age <= 0:
        return True
    created = cookie.get("_created", 0)
    now = now if now is not None else _time.time()
    return (now - created) >= max_age


def domain_matches(cookie, host):
    "هل ينطبق الكوكي على مضيف؟"
    cookie_domain = str(cookie.get("domain", "")).lower()
    host = str(host or "").lower()
    if not cookie_domain:
        return True
    return host == cookie_domain or host.endswith("." + cookie_domain)


def path_matches(cookie, request_path):
    "هل ينطبق الكوكي على مسار؟"
    cookie_path = str(cookie.get("path", "/")) or "/"
    request_path = str(request_path or "/")
    if request_path.startswith(cookie_path):
        return True
    if cookie_path.endswith("/") and request_path.startswith(cookie_path):
        return True
    prefix = cookie_path.rstrip("/")
    return request_path.startswith(prefix + "/")


def jar_add(jar, cookie, now=None):
    "يضيف/يحدّث كوكي في جرة (مفتاح: نطاق+مسار+اسم)."
    jar = dict(jar)
    now = now if now is not None else _time.time()
    stored = dict(cookie)
    stored["_created"] = now
    key = (str(stored.get("domain", "")) + "|" + str(stored.get("path", "/"))
           + "|" + str(stored.get("name", "")))
    jar[key] = stored
    return jar


def jar_for_request(jar, host, path, now=None):
    "يعيد الكوكيز المنطبقة على طلب."
    now = now if now is not None else _time.time()
    out = []
    for cookie in jar.values():
        if is_expired(cookie, now):
            continue
        if domain_matches(cookie, host) and path_matches(cookie, path):
            out.append(cookie)
    out.sort(key=lambda c: -len(str(c.get("path", "/"))))
    return out


def header_for_request(jar, host, path, now=None):
    "ترويسة Cookie جاهزة لطلب."
    matched = jar_for_request(jar, host, path, now)
    return format_cookie_header(matched)


def jar_purge_expired(jar, now=None):
    "ينظف الجرة من المنتهي."
    now = now if now is not None else _time.time()
    return {k: v for k, v in jar.items() if not is_expired(v, now)}


__all__ = [
    "parse_set_cookie", "format_cookie_header", "format_set_cookie",
    "is_expired", "domain_matches", "path_matches", "jar_add",
    "jar_for_request", "header_for_request", "jar_purge_expired",
]
