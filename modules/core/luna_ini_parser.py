"""luna_ini_parser — قارئ وكاتب INI مبسّط بأقسام وقيم متعددة الأسطر.

الأقسام بين قوسين، والمفاتيح قبل أي قسم تذهب إلى القسم الفارغ "".
التعليقات بـ ; أو #، والأسطر البادئة بمسافة تكمل قيمة المفتاح السابق.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


def parse_ini(text):
    """يوزع نص INI إلى dict[section][key] = value مع دمج الأقسام المكررة."""
    data = {"": {}}
    current = ""
    last_key = None
    for raw_line in (text or "").splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            last_key = None
            continue
        stripped = line.strip()
        if stripped.startswith(";") or stripped.startswith("#"):
            continue
        if stripped.startswith("[") and stripped.endswith("]") and len(stripped) >= 2:
            current = stripped[1:-1].strip()
            if current not in data:
                data[current] = {}
            last_key = None
            continue
        if line[:1] in (" ", "\t") and last_key is not None:
            data[current][last_key] = data[current][last_key] + "\n" + stripped
            continue
        if "=" in stripped:
            key, _, value = stripped.partition("=")
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            if key:
                data[current][key] = value
                last_key = key
            continue
        last_key = None
    return data


def sections(data):
    """يرجع أسماء الأقسام غير الفارغة بترتيب الظهور."""
    return [name for name in data if name]


def has_section(data, name):
    """يتحقق من وجود قسم."""
    return name in data


def get_value(data, section, key, default=None):
    """يرجع قيمة نصية خام أو الافتراضي."""
    return data.get(section, {}).get(key, default)


def get_int(data, section, key, default=0):
    """قيمة صحيحة مع دعم القاعدة الصفرية (0x/0o/0b)."""
    raw = get_value(data, section, key)
    if raw is None:
        return default
    try:
        return int(str(raw).strip(), 0)
    except ValueError:
        return default


def get_float(data, section, key, default=0.0):
    """قيمة عشرية أو الافتراضي."""
    raw = get_value(data, section, key)
    if raw is None:
        return default
    try:
        return float(str(raw).strip())
    except ValueError:
        return default


def get_bool(data, section, key, default=False):
    """قيمة ثنائية بالكلمات الشائعة."""
    raw = get_value(data, section, key)
    if raw is None:
        return default
    word = str(raw).strip().lower()
    if word in _TRUE:
        return True
    if word in _FALSE:
        return False
    return default


def get_list(data, section, key, sep=","):
    """يقسم قيمة إلى قائمة نظيفة حسب فاصل محدد."""
    raw = get_value(data, section, key)
    if raw is None:
        return []
    return [part.strip() for part in str(raw).split(sep) if part.strip()]


def dump_ini(data):
    """يكتب dict إلى نص INI؛ القيم متعددة الأسطر تُزاح أربع مسافات."""
    lines = []
    ordered = [name for name in data if name]
    if "" in data:
        ordered.append("")
    for idx, section in enumerate(ordered):
        if section:
            if lines:
                lines.append("")
            lines.append("[" + section + "]")
        for key in data[section]:
            value = str(data[section][key]).replace("\n", "\n    ")
            lines.append(str(key) + " = " + value)
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


__all__ = [
    "parse_ini", "sections", "has_section", "get_value", "get_int",
    "get_float", "get_bool", "get_list", "dump_ini",
]
