"""luna_url_split — تفكيك عناوين URL إلى مكوناتها دون مكتبة urllib.

المخطط، المستخدم، المضيف، المنفذ، المسار، الاستعلام، الجزء المقطوع.
مع التحقق وتطبيع المنفذ الافتراضي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_DEFAULT_PORTS = {"http": 80, "https": 443, "ftp": 21, "ws": 80, "wss": 443}


def split_url(text):
    """يفكك URL إلى قاموس مكونات؛ يرفع ValueError لصيغ مستحيلة.

    المفاتيح: scheme, userinfo, host, port, path, query, fragment.
    """
    text = str(text or "").strip()
    if not text:
        raise ValueError("empty url")
    scheme = ""
    rest = text
    if "://" in text:
        scheme, _, rest = text.partition("://")
        scheme = scheme.lower()
        if not scheme or not scheme[0].isalpha():
            raise ValueError("invalid scheme: " + scheme)
    fragment = ""
    if "#" in rest:
        rest, _, fragment = rest.partition("#")
    query = ""
    if "?" in rest:
        rest, _, query = rest.partition("?")
    userinfo = ""
    if "@" in rest:
        userinfo, _, rest = rest.rpartition("@")
    host = rest
    port = None
    if host.startswith("[") and "]" in host:
        close = host.index("]")
        host_body = host[1:close]
        after = host[close + 1:]
        if after.startswith(":"):
            port = after[1:]
        host = host_body
    elif ":" in host:
        host, _, port = host.partition(":")
    if not host:
        raise ValueError("missing host")
    path = ""
    if "/" in str(port or ""):
        port, _, path = port.partition("/")
        path = "/" + path
    elif not port and "/" in host:
        host, _, path = host.partition("/")
    port_value = None
    if port is not None:
        if port == "":
            port_value = None
        elif port.isdigit():
            port_value = int(port)
            if port_value > 65535:
                raise ValueError("port out of range: " + port)
        else:
            raise ValueError("invalid port: " + port)
    return {
        "scheme": scheme,
        "userinfo": userinfo,
        "host": host.lower(),
        "port": port_value,
        "path": path or "/",
        "query": query,
        "fragment": fragment,
    }


def is_valid(text):
    "تحقق غير رافع للخطأ."
    try:
        split_url(text)
        return True
    except ValueError:
        return False


def effective_port(parts):
    "المنفذ الفعلي مع الافتراضي حسب المخطط."
    if parts["port"] is not None:
        return parts["port"]
    return _DEFAULT_PORTS.get(parts["scheme"])


def host_with_port(parts):
    "يرجع host:port بصيغة جاهزة (مع أقواس لو IPv6)."
    port = effective_port(parts)
    host = parts["host"]
    if ":" in host:
        host = "[" + host + "]"
    if port is None:
        return host
    return host + ":" + str(port)


def build_url(parts):
    "يبني URL من قاموس مكونات (عكس split_url تقريبًا)."
    out = ""
    if parts.get("scheme"):
        out += parts["scheme"] + "://"
    if parts.get("userinfo"):
        out += parts["userinfo"] + "@"
    out += host_with_port(parts)
    path = parts.get("path") or "/"
    out += path
    if parts.get("query"):
        out += "?" + parts["query"]
    if parts.get("fragment"):
        out += "#" + parts["fragment"]
    return out


def join_path(parts, extra):
    "يرجع URL بمسار ممدود بمقطع إضافي نظيف."
    extra = str(extra or "").strip("/")
    base_path = (parts.get("path") or "/").rstrip("/")
    clone = dict(parts)
    clone["path"] = (base_path + "/" + extra) if extra else (base_path or "/")
    return clone


def file_name(parts):
    "آخر مقطع في المسار (اسم ملف) أو نص فارغ."
    path = parts.get("path") or "/"
    return path.rstrip("/").rsplit("/", 1)[-1]


__all__ = [
    "split_url", "is_valid", "effective_port", "host_with_port",
    "build_url", "join_path", "file_name",
]
