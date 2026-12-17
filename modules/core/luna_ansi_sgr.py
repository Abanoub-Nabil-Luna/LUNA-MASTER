"""luna_ansi_sgr — بناء أكواد ANSI SGR وتمحيصها من النصوص.

لوحة 256 لونًا وتفكيك آمن للنص الظاهر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

RESET = "\x1b[0m"
_ESC_RE = _re.compile(r"\x1b\[[0-9;]*m")
_CSI_RE = _re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

ATTRS = {
    "bold": 1, "dim": 2, "italic": 3, "underline": 4, "blink": 5,
    "reverse": 7, "hidden": 8, "strike": 9,
}

COLORS = {
    "black": 0, "red": 1, "green": 2, "yellow": 3,
    "blue": 4, "magenta": 5, "cyan": 6, "white": 7,
}


def sgr(codes):
    "يبني سلسلة هروب SGR من أرقام."
    values = [int(c) for c in codes]
    if any(not 0 <= v <= 107 for v in values):
        raise ValueError("SGR code out of range")
    return "\x1b[" + ";".join(str(v) for v in values) + "m"


def color_code(name, background=False, bright=False):
    "رمز لون قياسي 0-7 (أو الساطع 8-15)."
    if name not in COLORS:
        raise ValueError("unknown color: " + str(name))
    base = 8 if bright else 3
    if background:
        base = 9 if bright else 4
    return base * 10 + COLORS[name] if not background else base * 10 + COLORS[name]


def fg(name, text=None, bright=False):
    "يلوّن النص أماميًا."
    base = 8 if bright else 3
    code = base * 10 + COLORS[name]
    out = sgr([code]) + str(text if text is not None else "")
    return out + RESET


def bg(name, text=None, bright=False):
    "يلوّن النص خلفيًا."
    base = 9 if bright else 4
    code = base * 10 + COLORS[name]
    out = sgr([code]) + str(text if text is not None else "")
    return out + RESET


def attr(name, text):
    "يطبّق سمة مثل bold أو underline."
    if name not in ATTRS:
        raise ValueError("unknown attribute: " + str(name))
    return sgr([ATTRS[name]]) + str(text) + RESET


def xterm256(code, text=None, background=False):
    "لون من لوحة 256."
    if not 0 <= code <= 255:
        raise ValueError("xterm code must be in [0, 255]")
    prefix = 48 if background else 38
    out = sgr([prefix, 5, code]) + str(text if text is not None else "")
    return out + RESET


def rgb_ansi(r, g, b, text=None, background=False):
    "لون RGB مباشر (24 بت)."
    for v in (r, g, b):
        if not 0 <= v <= 255:
            raise ValueError("rgb out of range")
    prefix = 48 if background else 38
    out = sgr([prefix, 2, r, g, b]) + str(text if text is not None else "")
    return out + RESET


def visible_length(text):
    "طول النص الظاهر بلا أكواد الهروب."
    return len(strip_ansi(text))


def strip_ansi(text):
    "يزيل كل تسلسلات CSI."
    return _CSI_RE.sub("", str(text or ""))


def has_color(text):
    "هل يحتوي النص على أكواد لون؟"
    return bool(_ESC_RE.search(str(text or "")))


def split_segments(text):
    "يفكك نصًا ملوّنًا إلى (نص، رموز) متتابعة."
    data = str(text or "")
    segments = []
    active = []
    for piece in _ESC_RE.split(data):
        match = _ESC_RE.match(piece)
        if match:
            inner = match.group(0)[2:-1]
            nums = [int(x) for x in inner.split(";") if x]
            if nums == [0] or not nums:
                active = []
            else:
                active = nums
            rest = piece[match.end():]
            if rest:
                segments.append((rest, list(active)))
        elif piece:
            segments.append((piece, list(active)))
    return segments


def table_ansi_safe(rows, sep=" | "):
    "يجمع صفوفًا مع الحفاظ على المحاذاة الظاهرة."
    widths = []
    for row in rows:
        for i, cell in enumerate(row):
            vl = visible_length(str(cell))
            if i >= len(widths):
                widths.append(vl)
            elif vl > widths[i]:
                widths[i] = vl
    out_rows = []
    for row in rows:
        parts = []
        for i, cell in enumerate(row):
            text = str(cell)
            pad = widths[i] - visible_length(text)
            parts.append(text + " " * pad)
        out_rows.append(sep.join(parts).rstrip())
    return "\n".join(out_rows)


__all__ = [
    "RESET", "ATTRS", "COLORS", "sgr", "color_code", "fg", "bg", "attr",
    "xterm256", "rgb_ansi", "visible_length", "strip_ansi", "has_color",
    "split_segments", "table_ansi_safe",
]
