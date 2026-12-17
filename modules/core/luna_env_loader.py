"""luna_env_loader — تحميل نص ملف إعدادات بأسلوب .env إلى قاموس دون اعتماديات خارجية.

يدعم: التعليقات (#)، البادئة export، الاقتباس المفرد والمزدوج، محرّفات
الهروب داخل المزدوج، إزالة التعليق السطري للقيم غير المقتبسة، وتجاهل
الأسطر غير الصالحة بهدوء. جزء من دفعة w6 المساعدة في LUNA. مكتبة قياسية فقط.
"""
from __future__ import annotations

_TRUE_WORDS = {"1", "true", "yes", "on", "y", "t", "enabled"}
_FALSE_WORDS = {"0", "false", "no", "off", "n", "f", "disabled"}

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\"}


def _unescape_double(text):
    """يفك محرّفات الهروب داخل سلسلة مزدوجة الاقتباس."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in _ESCAPES:
            out.append(_ESCAPES[text[i + 1]])
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _clean_value(raw):
    """يقلّم القيمة ويفك الاقتباس؛ يرجع (القيمة، هل كانت مقتبسة)."""
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        quote = value[0]
        inner = value[1:-1]
        if quote == '"':
            return _unescape_double(inner), True
        return inner, True
    for idx, ch in enumerate(value):
        if ch == "#" and (idx == 0 or value[idx - 1] in " \t"):
            return value[:idx].rstrip(), False
    return value, False


def load_env_text(text):
    """يوزع نص .env ويرجع dict[str, str]؛ المفتاح الأخير يفوز عند التكرار."""
    env = {}
    for line in (text or "").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export ") or stripped.startswith("export\t"):
            stripped = stripped[len("export"):].lstrip()
        if "=" not in stripped:
            continue
        key, _, raw_value = stripped.partition("=")
        key = key.strip()
        if not key or any(ch.isspace() for ch in key):
            continue
        value, _quoted = _clean_value(raw_value)
        env[key] = value
    return env


def get_str(env, key, default=None):
    """يرجع قيمة نصية أو الافتراضي."""
    if key in env:
        return env[key]
    return default


def get_bool(env, key, default=False):
    """يفسر القيم الشائعة كثنائي؛ القيمة غير المعروفة ترجع الافتراضي."""
    if key not in env:
        return default
    word = env[key].strip().lower()
    if word in _TRUE_WORDS:
        return True
    if word in _FALSE_WORDS:
        return False
    return default


def get_int(env, key, default=0):
    """يرجع عددًا صحيحًا؛ يقبل 0x/0o/0b مع القاعدة الصفرية."""
    if key not in env:
        return default
    try:
        return int(env[key].strip(), 0)
    except ValueError:
        return default


def get_float(env, key, default=0.0):
    """يرجع عددًا عشريًا أو الافتراضي عند الفشل."""
    if key not in env:
        return default
    try:
        return float(env[key].strip())
    except ValueError:
        return default


def merge_env(base, override):
    """يدمج قاموسين؛ قيم override تفوز، ولا يعدّل المدخلات."""
    merged = dict(base)
    merged.update(override)
    return merged


def mask_secrets(env, keys):
    """يرجع نسخة مقنّعة لمفاتيح محددة بنجوم بطول القيمة (للسجلات الآمنة)."""
    masked = dict(env)
    for key in keys:
        if key in masked:
            masked[key] = "*" * max(len(masked[key]), 1)
    return masked


def dump_env_text(env):
    """يكتب قاموسًا كنص .env قابل لإعادة التحليل (اقتباس مزدوج دائمًا)."""
    lines = []
    for key in env:
        safe = str(env[key])
        safe = safe.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
        lines.append(str(key) + '="' + safe + '"')
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


__all__ = [
    "load_env_text", "get_str", "get_bool", "get_int", "get_float",
    "merge_env", "mask_secrets", "dump_env_text",
]
