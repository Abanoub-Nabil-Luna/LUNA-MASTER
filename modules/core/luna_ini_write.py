"""luna_ini_write — قراءة وكتابة ملفات INI.

أقسام ومفاتيح مع تعليقات؛ لا اعتماد على configparser. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_ini(text):
    "يحلل محتوى INI إلى قاموس أقسام."
    data = {}
    current = data.setdefault("_", {})
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith((";", "#")):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            if not section:
                raise ValueError("empty section name")
            current = data.setdefault(section, {})
            continue
        key, sep, value = line.partition("=")
        if not sep:
            key, sep, value = line.partition(":")
        if not sep:
            raise ValueError("line without separator: " + raw_line)
        current[key.strip()] = value.strip().strip('"').strip("'")
    return data


def dump_ini(data, sort_keys=False):
    "يبني نص INI من قاموس."
    lines = []
    top = data.get("_", {})
    keys = sorted(top) if sort_keys else list(top)
    for key in keys:
        lines.append(str(key) + " = " + str(top[key]))
    sections = [s for s in data if s != "_"]
    if sort_keys:
        sections.sort()
    for section in sections:
        if lines:
            lines.append("")
        lines.append("[" + section + "]")
        items = data[section]
        item_keys = sorted(items) if sort_keys else list(items)
        for key in item_keys:
            lines.append(str(key) + " = " + str(items[key]))
    return "\n".join(lines) + "\n"


def get_value(data, section, key, default=None):
    "قيمة مفتاح في قسم (أو الجذر)."
    if section is None:
        return data.get("_", {}).get(key, default)
    return data.get(section, {}).get(key, default)


def set_value(data, section, key, value):
    "يضبط قيمة (نسخة جديدة)."
    data = dict(data)
    target = dict(data.get(section or "_", {}))
    target[key] = value
    data[section or "_"] = target
    return data


def remove_key(data, section, key):
    "يحذف مفتاحًا؛ يرجع (نسخة، هل حُذف)."
    data = dict(data)
    target = dict(data.get(section or "_", {}))
    existed = key in target
    target.pop(key, None)
    data[section or "_"] = target
    return data, existed


def section_names(data):
    "أسماء الأقسام الفعلية بلا الجذر."
    return [s for s in data if s != "_"]


def has_section(data, section):
    "هل القسم موجود؟"
    return section in data and section != "_"


def to_dict_of_strings(data):
    "يحوّل كل القيم إلى نصوص للتوافق."
    out = {}
    for section, items in data.items():
        out[section] = {str(k): str(v) for k, v in items.items()}
    return out


def typed_value(value):
    "يحاول تحويل النص إلى عدد أو منطقية."
    text = str(value).strip()
    low = text.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text


def parse_typed(text):
    "يحلل INI مع تحويل الأنواع."
    raw = parse_ini(text)
    return {section: {k: typed_value(v) for k, v in items.items()}
            for section, items in raw.items()}


def roundtrip_check(text):
    "هل التحليل ثم الصياغة يعيد نفس البيانات؟"
    data = parse_ini(text)
    rebuilt = dump_ini(data)
    return parse_ini(rebuilt) == data


__all__ = [
    "parse_ini", "dump_ini", "get_value", "set_value", "remove_key",
    "section_names", "has_section", "to_dict_of_strings", "typed_value",
    "parse_typed", "roundtrip_check",
]
