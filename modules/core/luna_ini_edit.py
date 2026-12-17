"""luna_ini_edit — تعديلات محفوظة على نص INI.

تعديل قيمة مع الحفاظ على بقية النص حرفيًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def locate_section(text, section):
    "يرجع (بداية، نهاية) نص القسم أو None."
    lines = str(text).splitlines(keepends=True)
    start = None
    end = len(lines)
    target = "[" + str(section).strip() + "]"
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped == target and start is None:
            start = index
            continue
        if start is not None and stripped.startswith("[") and stripped.endswith("]"):
            end = index
            break
    if start is None:
        return None
    return start, end


def get_in_section(text, section, key):
    "يقرأ قيمة مفتاح من قسم داخل النص الأصلي."
    bounds = locate_section(text, section)
    if bounds is None:
        return None
    start, end = bounds
    lines = str(text).splitlines()
    pattern = _re.compile(r"^(\s*)" + _re.escape(str(key)) + r"\s*=\s*(.*?)\s*$")
    for line in lines[start:end]:
        match = pattern.match(line)
        if match:
            return match.group(2).strip('"').strip("'")
    return None


def set_in_section(text, section, key, value):
    "يعدّل أو يضيف مفتاحًا في قسم مع الحفاظ على التنسيق."
    text = str(text or "")
    bounds = locate_section(text, section)
    new_line_pattern = _re.compile(
        r"^(\s*)" + _re.escape(str(key)) + r"\s*=.*$", _re.MULTILINE)
    if bounds is not None:
        start, end = bounds
        lines = text.splitlines(keepends=True)
        segment = "".join(lines[start:end])
        if new_line_pattern.search(segment):
            replaced = new_line_pattern.sub(
                lambda m: m.group(1) + str(key) + " = " + str(value), segment)
            return "".join(lines[:start]) + replaced + "".join(lines[end:])
        insert_at = end
        insertion = str(key) + " = " + str(value) + "\n"
        return "".join(lines[:insert_at]) + insertion + "".join(lines[insert_at:])
    body = "[" + str(section) + "]\n" + str(key) + " = " + str(value) + "\n"
    if text and not text.endswith("\n"):
        text += "\n"
    return text + body


def remove_in_section(text, section, key):
    "يحذف مفتاحًا من قسم إن وجد."
    text = str(text or "")
    bounds = locate_section(text, section)
    if bounds is None:
        return text, False
    start, end = bounds
    lines = text.splitlines(keepends=True)
    pattern = _re.compile(r"^\s*" + _re.escape(str(key)) + r"\s*=.*\n?$")
    kept = lines[:start]
    removed = False
    for line in lines[start:end]:
        if pattern.match(line):
            removed = True
            continue
        kept.append(line)
    kept.extend(lines[end:])
    return "".join(kept), removed


def rename_section(text, old, new):
    "يعيد تسمية قسم."
    target = "[" + str(old).strip() + "]"
    replacement = "[" + str(new).strip() + "]"
    lines = str(text or "").splitlines(keepends=True)
    out = []
    changed = False
    for line in lines:
        if line.strip() == target:
            out.append(replacement + ("\n" if line.endswith("\n") else ""))
            changed = True
        else:
            out.append(line)
    if not changed:
        raise ValueError("section not found: " + str(old))
    return "".join(out)


def section_keys(text, section):
    "مفاتيح قسم نصيًا بترتيبها."
    bounds = locate_section(text, section)
    if bounds is None:
        return []
    start, end = bounds
    lines = str(text).splitlines()
    keys = []
    pattern = _re.compile(r"^\s*([^=:#\[]+?)\s*=")
    for line in lines[start:end]:
        match = pattern.match(line)
        if match:
            keys.append(match.group(1).strip())
    return keys


def diff_sections(old_text, new_text, section):
    "مفاتيح تغيرت بين نسختي قسم."
    def to_map(text):
        bounds = locate_section(text, section)
        if bounds is None:
            return {}
        start, end = bounds
        result = {}
        for line in str(text).splitlines()[start:end]:
            k, sep, v = line.partition("=")
            if sep:
                result[k.strip()] = v.strip()
        return result
    before = to_map(old_text)
    after = to_map(new_text)
    changed = [k for k in before if k in after and before[k] != after[k]]
    added = [k for k in after if k not in before]
    removed = [k for k in before if k not in after]
    return {"changed": changed, "added": added, "removed": removed}


__all__ = [
    "locate_section", "get_in_section", "set_in_section",
    "remove_in_section", "rename_section", "section_keys", "diff_sections",
]
