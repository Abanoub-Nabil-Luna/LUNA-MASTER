"""luna_url_join — تجميع أجزاء الروابط.

دمج قاعدة ومسار واستعلام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_parts(url):
        "يحلل رابطًا إلى أجزاء."
        text = str(url)
        scheme = ""
        rest = text
        if "://" in text:
            scheme, rest = text.split("://", 1)
        netloc = ""
        if "/" in rest:
            netloc, rest = rest.split("/", 1)
            path = "/" + rest
        else:
            path = "/"
        query = ""
        if "?" in path:
            path, query = path.split("?", 1)
        fragment = ""
        if "#" in path:
            path, fragment = path.split("#", 1)
        elif "#" in query:
            query, fragment = query.split("#", 1)
        return {"scheme": scheme, "netloc": netloc, "path": path, "query": query, "fragment": fragment}


def url_join(*parts):
        "يجمع أجزاء رابط."
        joined = ""
        for part in parts:
            part = str(part).strip("/")
            if not part:
                continue
            joined = part if not joined else joined + "/" + part
        return joined


def url_join_full(base, path, query=None, fragment=None):
        "يجمع رابطًا كاملًا من قاعدة ومسار."
        url = url_join(base, path)
        if query:
            url += "?" + str(query).lstrip("?")
        if fragment:
            url += "#" + str(fragment).lstrip("#")
        return url


def normalize_url(url):
        "يطبّع رابطًا: شرطة نهاية ونقاط."
        parts = parse_parts(url)
        segments = []
        for segment in parts["path"].split("/"):
            if segment in ("", "."):
                continue
            if segment == "..":
                if segments and segments[-1] != "..":
                    segments.pop()
                else:
                    segments.append("..")
                continue
            segments.append(segment)
        parts["path"] = "/" + "/".join(segments) if parts["netloc"] else "/".join(segments) or "/"
        out = ""
        if parts["scheme"]:
            out += parts["scheme"] + "://"
        if parts["netloc"]:
            out += parts["netloc"]
        out += parts["path"]
        if parts["query"]:
            out += "?" + parts["query"]
        if parts["fragment"]:
            out += "#" + parts["fragment"]
        return out


def is_same_origin(url_a, url_b):
        "هل الأصل نفسه؟"
        a = parse_parts(url_a)
        b = parse_parts(url_b)
        return a["scheme"] == b["scheme"] and a["netloc"] == b["netloc"] and bool(a["netloc"])


def absolute_url(base, href):
        "يطلق رابطًا نسبيًا على قاعدة."
        if "://" in str(href):
            return str(href)
        if str(href).startswith("/"):
            parts = parse_parts(base)
            return normalize_url(parts["scheme"] + "://" + parts["netloc"] + href)
        parts = parse_parts(base)
        directory = parts["path"].rsplit("/", 1)[0]
        return normalize_url(parts["scheme"] + "://" + parts["netloc"] + directory + "/" + href)


__all__ = [
        "parse_parts", "url_join", "url_join_full", "normalize_url",
        "is_same_origin", "absolute_url",
]
