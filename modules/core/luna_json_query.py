"""luna_json_query — استعلام JSON بمسارات نقطية مع فواصل مصفوفات ودوال مساعدة.

المسار مثل: user.name أو items[0].price أو items[*].id.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import json as _json
import re as _re

_TOKEN = _re.compile(r"\.([^.\[\]]+)|\[(\*|-?\d+)\]")


def parse_path(path):
    """يحلل مسارًا نقطيًا إلى خطوات: مفاتيح نصية وفهارس صحيحة أو "*".

    أمثلة: "a.b" -> ["a", "b"]؛ "items[0]" -> ["items", 0]؛
    "items[*].id" -> ["items", "*", "id"].
    """
    steps = []
    cleaned = (path or "").strip()
    if cleaned.startswith("."):
        cleaned = cleaned[1:]
    base, _, rest = cleaned.partition(".")
    if base:
        steps.extend(_parse_segment(base))
    while rest:
        head, _, rest = rest.partition(".")
        steps.extend(_parse_segment(head))
    return steps


def _parse_segment(segment):
    segment = segment.strip()
    steps = []
    match = _re.match(r"^([^\[\]]*)((\[[^\[\]]*\])*)$", segment)
    if not match:
        raise ValueError("invalid path segment: " + segment)
    name = match.group(1)
    if name:
        steps.append(name)
    for idx, key in _re.findall(r"\[([^\[\]]*)\]", match.group(2) or ""):
        key = key.strip()
        if key == "*":
            steps.append("*")
        elif _re.match(r"^-?\d+$", key):
            steps.append(int(key))
        else:
            raise ValueError("invalid index: " + key)
    return steps


def _walk(value, steps):
    """يتتبع القيمة عبر الخطوات؛ "*" يشعّ عبر القوائم."""
    if not steps:
        return [value]
    step, rest = steps[0], steps[1:]
    if step == "*":
        if isinstance(value, list):
            out = []
            for item in value:
                out.extend(_walk(item, rest))
            return out
        return []
    if isinstance(value, dict) and isinstance(step, str):
        if step in value:
            return _walk(value[step], rest)
        return []
    if isinstance(value, list) and isinstance(step, int):
        idx = step if step >= 0 else len(value) + step
        if 0 <= idx < len(value):
            return _walk(value[idx], rest)
        return []
    return []


def query(data, path, default=None):
    """يرجع أول قيمة على المسار أو الافتراضي."""
    found = _walk(data, parse_path(path))
    if not found:
        return default
    return found[0]


def query_all(data, path):
    """يرجع كل القيم المطابقة (مع الشعّ عبر "*")."""
    return _walk(data, parse_path(path))


def has_path(data, path):
    """يتحقق من وجود قيمة على المسار (حتى لو None)."""
    return len(_walk(data, parse_path(path))) > 0


def set_path(data, path, value):
    """يعيّن قيمة على مسار موجود؛ يرجع نسخة جديدة ولا يعدّل الأصل."""
    import copy as _copy
    clone = _copy.deepcopy(data)
    steps = parse_path(path)
    if not steps:
        return clone
    node = clone
    for step in steps[:-1]:
        if isinstance(step, int) and isinstance(node, list):
            while len(node) <= step:
                node.append(None)
            if node[step] is None:
                node[step] = {}
            node = node[step]
        elif isinstance(node, dict):
            if node.get(step) is None:
                node[step] = {}
            node = node[step]
        else:
            return clone
    last = steps[-1]
    if isinstance(node, dict) and isinstance(last, str):
        node[last] = value
    elif isinstance(node, list) and isinstance(last, int):
        while len(node) <= last:
            node.append(None)
        node[last] = value
    return clone


def loads(text):
    """تحليل JSON مع رسالة خطأ عربية واضحة."""
    try:
        return _json.loads(text)
    except ValueError as exc:
        raise ValueError("JSON غير صالح: " + str(exc))


def dumps(data, indent=None):
    """تسلسل JSON مع ضمان حروف غير ASCII ظاهرة كما هي."""
    return _json.dumps(data, ensure_ascii=False, indent=indent, sort_keys=False)


def flatten(data, prefix="", sep="."):
    """تسطيح قواميس متداخلة إلى مسارات نقطية."""
    items = {}
    if isinstance(data, dict):
        for key in data:
            child_prefix = str(key) if not prefix else prefix + sep + str(key)
            items.update(flatten(data[key], child_prefix, sep))
    elif isinstance(data, list):
        for idx, item in enumerate(data):
            child_prefix = prefix + "[" + str(idx) + "]"
            items.update(flatten(item, child_prefix, sep))
    else:
        items[prefix] = data
    return items


__all__ = [
    "parse_path", "query", "query_all", "has_path", "set_path",
    "loads", "dumps", "flatten",
]
