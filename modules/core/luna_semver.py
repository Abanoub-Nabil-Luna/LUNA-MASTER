"""luna_semver — نسخ دلالية 2.0.0: تحليل، مقارنة، وترقية.

PRERELEASE وBUILD مع ترتيب معياري. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_SEMVER = _re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)


def parse(version):
    "يحلل نسخة إلى قاموس مكونات."
    data = str(version or "").strip()
    if data.startswith("v") or data.startswith("V"):
        data = data[1:]
    match = _SEMVER.match(data)
    if not match:
        raise ValueError("invalid semver: " + str(version))
    major, minor, patch, prerelease, build = match.groups()
    return {
        "major": int(major),
        "minor": int(minor),
        "patch": int(patch),
        "prerelease": prerelease or "",
        "build": build or "",
    }


def format_version(parts):
    "يبني نص نسخة من قاموس."
    text = "{major}.{minor}.{patch}".format(**{
        "major": parts["major"], "minor": parts["minor"], "patch": parts["patch"],
    })
    if parts.get("prerelease"):
        text += "-" + parts["prerelease"]
    if parts.get("build"):
        text += "+" + parts["build"]
    return text


def is_valid(version):
    "تحقق غير رافع."
    try:
        parse(version)
        return True
    except ValueError:
        return False


def _prerelease_key(pre):
    if not pre:
        return (1,)
    identifiers = pre.split(".")
    key = []
    for ident in identifiers:
        if ident.isdigit():
            key.append((0, int(ident), ""))
        else:
            key.append((1, 0, ident))
    return (0, key)


def compare(a, b):
    "مقارنة معيارية: سالب/صفر/موجب."
    pa, pb = parse(a), parse(b)
    core_a = (pa["major"], pa["minor"], pa["patch"])
    core_b = (pb["major"], pb["minor"], pb["patch"])
    if core_a != core_b:
        return -1 if core_a < core_b else 1
    ka, kb = _prerelease_key(pa["prerelease"]), _prerelease_key(pb["prerelease"])
    if ka == kb:
        return 0
    return -1 if ka < kb else 1


def sort_versions(versions):
    "يرتب نسخًا تصاعديًا."
    return sorted(versions, key=_functools_cmp)


def _functools_cmp(version):
    import functools as _functools
    return _functools.cmp_to_key(lambda x, y: compare(x, y))(version)


def max_version(versions):
    "أعلى نسخة."
    if not versions:
        raise ValueError("empty versions")
    return sort_versions(versions)[-1]


def bump(version, part):
    "يرفع جزءًا: major/minor/patch مع إسقاط pre/build."
    parts = parse(version)
    if part == "major":
        parts["major"] += 1
        parts["minor"] = 0
        parts["patch"] = 0
    elif part == "minor":
        parts["minor"] += 1
        parts["patch"] = 0
    elif part == "patch":
        parts["patch"] += 1
    else:
        raise ValueError("unknown part: " + str(part))
    parts["prerelease"] = ""
    parts["build"] = ""
    return format_version(parts)


def bump_prerelease(version, label="rc"):
    "يضيف/يرفع prerelease رقميًا."
    parts = parse(version)
    current = parts["prerelease"]
    if current and "." in current and current.split(".")[-1].isdigit():
        base = ".".join(current.split(".")[:-1])
        parts["prerelease"] = base + "." + str(int(current.split(".")[-1]) + 1)
    else:
        parts["prerelease"] = label + ".1"
    parts["build"] = ""
    return format_version(parts)


def satisfies(version, constraint):
    "تحقق قيد مبسط: ^, ~, >=, <=, >, <, =, x.*"
    constraint = str(constraint or "").strip()
    if constraint.startswith("^"):
        base = parse(constraint[1:])
        v = parse(version)
        if base["major"] > 0:
            return (v["major"] == base["major"]
                    and (v["major"], v["minor"], v["patch"]) >= (base["major"], base["minor"], base["patch"]))
        if base["minor"] > 0:
            return (v["major"] == 0 and v["minor"] == base["minor"]
                    and (v["minor"], v["patch"]) >= (base["minor"], base["patch"]))
        return (v["major"], v["minor"], v["patch"]) == (0, 0, base["patch"])
    if constraint.startswith("~"):
        base = parse(constraint[1:])
        v = parse(version)
        return (v["major"] == base["major"] and v["minor"] == base["minor"]
                and (v["major"], v["minor"], v["patch"]) >= (base["major"], base["minor"], base["patch"]))
    if constraint.endswith(".*") or constraint == "*":
        if constraint == "*":
            return True
        prefix = constraint[:-2].split(".")
        v = parse(version)
        core = [v["major"], v["minor"], v["patch"]]
        return core[:len(prefix)] == [int(p) for p in prefix]
    for op in (">=", "<=", ">", "<", "="):
        if constraint.startswith(op):
            target = constraint[len(op):]
            c = compare(version, target)
            return {">=": c >= 0, "<=": c <= 0, ">": c > 0, "<": c < 0, "=": c == 0}[op]
    return compare(version, constraint) == 0


__all__ = [
    "parse", "format_version", "is_valid", "compare", "sort_versions",
    "max_version", "bump", "bump_prerelease", "satisfies",
]
