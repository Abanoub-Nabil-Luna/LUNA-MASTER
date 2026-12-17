"""luna_glob_match — مطابقة أنماط glob مع دعم ** وترجمة regex.

مطابقة مسارات ونصوص بطريقة fnmatch موسعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def translate(pattern):
    "يترجم نمط glob إلى regex نصي."
    data = str(pattern or "")
    out = []
    i = 0
    n = len(data)
    while i < n:
        ch = data[i]
        if ch == "*":
            if i + 1 < n and data[i + 1] == "*":
                out.append(".*")
                i += 2
                if i < n and data[i] == "/":
                    i += 1
            else:
                out.append("[^/]*")
                i += 1
        elif ch == "?":
            out.append("[^/]")
            i += 1
        elif ch == "[":
            end = data.find("]", i + 1)
            if end == -1:
                out.append(_re.escape(ch))
                i += 1
            else:
                inner = data[i + 1:end]
                if inner.startswith("!"):
                    inner = "^" + inner[1:]
                out.append("[" + inner + "]")
                i = end + 1
        else:
            out.append(_re.escape(ch))
            i += 1
    return "^" + "".join(out) + "$"


def match(pattern, text):
    "مطابقة نمط واحد."
    regex = _re.compile(translate(pattern))
    return regex.match(str(text or "")) is not None


def match_any(patterns, text):
    "هل يطابق أي نمط؟"
    return any(match(p, text) for p in patterns)


def filter_matches(patterns, items):
    "يرجع العناصر المطابقة لأي نمط."
    compiled = [(_re.compile(translate(p)), p) for p in patterns]
    out = []
    for item in items:
        text = str(item)
        if any(rx.match(text) for rx, _p in compiled):
            out.append(item)
    return out


def best_match(patterns, text):
    "أول نمط يطابق أو None."
    for p in patterns:
        if match(p, text):
            return p
    return None


def split_patterns(text, sep=","):
    "يفصل أنماطًا عن نص واحد."
    return [p.strip() for p in str(text or "").split(sep) if p.strip()]


def ignore_match(ignore_file_text, path):
    "مطابقة ملف تجاهل مبسط (أسطر أنماط وتعليقات)."
    patterns = []
    for line in str(ignore_file_text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("!"):
            if match(line[1:], path):
                return False
        else:
            patterns.append(line)
    return match_any(patterns, path)


__all__ = [
    "translate", "match", "match_any", "filter_matches",
    "best_match", "split_patterns", "ignore_match",
]
