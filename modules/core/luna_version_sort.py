"""luna_version_sort — ترتيب طبيعي لأرقام الإصدارات.

مقارنة مكونات رقمية ونصية، وترتيب قوائم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_SPLIT_RE = _re.compile(r"(\d+|[a-zA-Z]+)")


def parse_version(text):
    "يفكك إصدارًا إلى (أرقام، لاحقة)."
    text = str(text or "").strip()
    core, _, suffix = text.partition("-")
    parts = []
    for token in _SPLIT_RE.split(core):
        if not token:
            continue
        if token.isdigit():
            parts.append((0, int(token)))
        else:
            parts.append((1, token.lower()))
    return parts, suffix.lower()


def compare(a, b):
    "مقارنة نسختين: -1 أصغر، 0 متساوٍ، 1 أكبر."
    pa, sa = parse_version(a)
    pb, sb = parse_version(b)
    for (ka, va), (kb, vb) in zip(pa, pb):
        if (ka, va) != (kb, vb):
            return -1 if (ka, va) < (kb, vb) else 1
    if len(pa) != len(pb):
        return -1 if len(pa) < len(pb) else 1
    if sa != sb:
        return -1 if sa < sb else 1
    return 0


def sort_versions(versions):
    "يرجع نسخًا مرتبة تصاعديًا."
    return sorted(versions, key=_SortKey)


class _SortKey:
    "مفتاح ترتيب داخلي."

    def __init__(self, text):
        self.text = str(text)

    def __lt__(self, other):
        return compare(self.text, other.text) == -1

    def __eq__(self, other):
        return compare(self.text, other.text) == 0


def is_older(a, b):
    "هل a أقدم من b؟"
    return compare(a, b) == -1


def max_version(versions):
    "أحدث نسخة."
    versions = list(versions)
    if not versions:
        raise ValueError("empty version list")
    best = versions[0]
    for v in versions[1:]:
        if compare(v, best) == 1:
            best = v
    return best


def min_version(versions):
    "أقدم نسخة."
    versions = list(versions)
    if not versions:
        raise ValueError("empty version list")
    best = versions[0]
    for v in versions[1:]:
        if compare(v, best) == -1:
            best = v
    return best


def satisfies(version, spec):
    "فحص شرط مثل '>=1.2.0' أو '<2' أو '==1.0.0'."
    version = str(version)
    spec = str(spec).strip()
    for operator in (">=", "<=", "==", "!=", ">", "<"):
        if spec.startswith(operator):
            target = spec[len(operator):].strip()
            result = compare(version, target)
            if operator == ">=":
                return result >= 0
            if operator == "<=":
                return result <= 0
            if operator == "==":
                return result == 0
            if operator == "!=":
                return result != 0
            if operator == ">":
                return result == 1
            return result == -1
    raise ValueError("bad spec: " + spec)


def bump(version, part="patch"):
    "يرفع مكونًا: major/minor/patch."
    core, _, suffix = str(version).partition("-")
    numeric = [int(t) for t in _re.findall(r"\d+", core)]
    while len(numeric) < 3:
        numeric.append(0)
    if part == "major":
        numeric = [numeric[0] + 1, 0, 0]
    elif part == "minor":
        numeric = [numeric[0], numeric[1] + 1, 0]
    elif part == "patch":
        numeric = [numeric[0], numeric[1], numeric[2] + 1]
    else:
        raise ValueError("unknown part: " + str(part))
    out = ".".join(str(n) for n in numeric)
    if suffix:
        out += "-" + suffix
    return out


__all__ = [
    "parse_version", "compare", "sort_versions", "is_older",
    "max_version", "min_version", "satisfies", "bump",
]
