"""luna_path_ops — عمليات مسارات آمنة بلا اعتماديات.

تطبيع، تقسيم، أجزاء، تمديدات، ومقارنات نسبية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_UNSAFE = _re.compile(r"[\x00]|(^|/)\.\.(/|$)")


def normalize(path):
    "يطبّع مسارًا: يوحّد الفواصل ويحل . و.."
    data = str(path or "").replace("\\\\", "/")
    absolute = data.startswith("/")
    parts = []
    for part in data.split("/"):
        if not part or part == ".":
            continue
        if part == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            elif not absolute:
                parts.append("..")
            continue
        parts.append(part)
    out = "/".join(parts)
    return ("/" if absolute else "") + out


def is_safe(path):
    "هل المسار آمن (لا هروب من الجذر ولا محارف تحكم)؟"
    data = str(path or "")
    if not data:
        return False
    if _UNSAFE.search(data.replace("\\\\", "/")):
        return False
    return ".." not in data.split("/")


def join(*parts):
    "يجمع أجزاء مسار مع تطبيع."
    joined = "/".join(str(p) for p in parts if str(p))
    return normalize(joined)


def parts(path):
    "يقطع المسار لأجزاء."
    data = normalize(path)
    return [p for p in data.split("/") if p]


def filename(path):
    "اسم الملف."
    pts = parts(path)
    return pts[-1] if pts else ""


def stem(path):
    "اسم الملف بلا تمديد."
    name = filename(path)
    if name.startswith(".") and name.count(".") == 1:
        return name
    return name.rsplit(".", 1)[0] if "." in name else name


def extension(path):
    "التمديد بحرف صغير أو فارغ."
    name = filename(path)
    if name.startswith(".") and name.count(".") == 1:
        return ""
    return name.rsplit(".", 1)[1].lower() if "." in name else ""


def parent(path):
    "المسار الأب."
    pts = parts(path)
    if not pts:
        return ""
    return normalize("/".join(pts[:-1]))


def change_extension(path, new_ext):
    "يستبدل التمديد."
    new_ext = str(new_ext or "").lstrip(".")
    name = filename(path)
    if name.startswith(".") and name.count(".") == 1:
        base = name
    else:
        base = name.rsplit(".", 1)[0] if "." in name else name
    folder = parent(path)
    new_name = base + ("." + new_ext if new_ext else "")
    return join(folder, new_name) if folder else new_name


def relative_to(path, base):
    "مسار نسبي من قاعدة أو None."
    p = parts(path)
    b = parts(base)
    i = 0
    while i < len(p) and i < len(b) and p[i] == b[i]:
        i += 1
    if i < len(b):
        return None
    return "/".join(p[i:]) or "."


def is_absolute(path):
    "هل المسار مطلق؟"
    return str(path or "").replace("\\\\", "/").startswith("/")


def common_ancestor(paths):
    "أعمق سلف مشترك لمسارات."
    if not paths:
        return ""
    lists = [parts(p) for p in paths]
    common = lists[0]
    for lst in lists[1:]:
        new_common = []
        for a, b in zip(common, lst):
            if a != b:
                break
            new_common.append(a)
        common = new_common
    return "/".join(common)


__all__ = [
    "normalize", "is_safe", "join", "parts", "filename", "stem",
    "extension", "parent", "change_extension", "relative_to",
    "is_absolute", "common_ancestor",
]
