"""luna_path_join — تجميع وتفكيك المسارات.

مسارات POSIX آمنة بلا مكتبات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SEPARATOR = "/"


def path_join(*parts):
        "يجمع أجزاء مسار بذكاء."
        joined = ""
        for part in parts:
                part = str(part)
                if not part:
                        continue
                if part.startswith(SEPARATOR) or not joined:
                        joined = part
                else:
                        joined = joined.rstrip(SEPARATOR) + SEPARATOR + part
        return normalize_path(joined) if joined else ""


def normalize_path(path):
        "يطبّع المسار: نقطتين وإضافات."
        absolute = str(path).startswith(SEPARATOR)
        out = []
        for part in str(path).split(SEPARATOR):
                if part in ("", "."):
                        continue
                if part == "..":
                        if out and out[-1] != "..":
                                out.pop()
                        elif not absolute:
                                out.append("..")
                        continue
                out.append(part)
        result = SEPARATOR.join(out)
        if absolute:
                return SEPARATOR + result
        return result or "."


def path_split(path):
        "يقسم إلى (الجذر، الذيل)."
        path = str(path).rstrip(SEPARATOR)
        if not path:
                return ("", "")
        index = path.rfind(SEPARATOR)
        if index == -1:
                return ("", path)
        head = path[:index]
        tail = path[index + 1:]
        return (head or SEPARATOR, tail)


def path_extension(path):
        "الامتداد بلا النقطة."
        name = path_split(str(path))[1]
        index = name.rfind(".")
        if index <= 0:
                return ""
        return name[index + 1:]


def path_stem(path):
        "الاسم دون امتداد."
        name = path_split(str(path))[1]
        index = name.rfind(".")
        if index <= 0:
                return name
        return name[:index]


def path_is_under(parent, child):
        "هل child داخل parent؟"
        parent = normalize_path(parent)
        child = normalize_path(child)
        if parent == SEPARATOR:
                return child.startswith(SEPARATOR)
        if not parent.startswith(SEPARATOR) != (not child.startswith(SEPARATOR)):
                return False
        return child == parent or child.startswith(parent.rstrip(SEPARATOR) + SEPARATOR)


def relative_path(base, target):
        "مسار نسبي من base إلى target (نظري مبسط)."
        base_parts = [p for p in normalize_path(base).split(SEPARATOR) if p and p != "."]
        target_parts = [p for p in normalize_path(target).split(SEPARATOR) if p and p != "."]
        common = 0
        while common < len(base_parts) and common < len(target_parts) and base_parts[common] == target_parts[common]:
                common += 1
        ups = [".."] * (len(base_parts) - common)
        return SEPARATOR.join(ups + target_parts[common:]) or "."


__all__ = [
        "path_join", "normalize_path", "path_split", "path_extension",
        "path_stem", "path_is_under", "relative_path",
]
