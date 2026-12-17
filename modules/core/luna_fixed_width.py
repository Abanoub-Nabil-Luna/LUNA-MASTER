"""luna_fixed_width — قراءة وكتابة سجلات النص ثابتة العرض (fixed-width).

تعريف حقول بالاسم والبداية والطول والمحاذاة، مع حشو وقص آمنين.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def define_fields(*specs):
    "يبني قائمة حقول من أزواج (الاسم، الطول) أو ثلاثيات (اسم، طول، محاذاة)."
    fields = []
    for spec in specs:
        if len(spec) == 2:
            name, width = spec
            align = "left"
        else:
            name, width, align = spec
        if width <= 0:
            raise ValueError("field width must be positive: " + name)
        if align not in ("left", "right"):
            raise ValueError("align must be left or right: " + name)
        fields.append({"name": name, "width": int(width), "align": align})
    return fields


def _widths(fields):
    return [f["width"] for f in fields]


def _offsets(fields):
    offsets = []
    pos = 0
    for f in fields:
        offsets.append(pos)
        pos += f["width"]
    return offsets


def total_width(fields):
    "العرض الكلي للسجل."
    return sum(_widths(fields))


def pack_record(fields, values):
    "يحوّل قيمًا إلى سجل ثابت العرض حسب التعريف."
    if len(values) != len(fields):
        raise ValueError("expected " + str(len(fields)) + " values, got " + str(len(values)))
    parts = []
    for field, value in zip(fields, values):
        text = "" if value is None else str(value)
        width = field["width"]
        if len(text) > width:
            text = text[:width]
        if field["align"] == "right":
            parts.append(text.rjust(width))
        else:
            parts.append(text.ljust(width))
    return "".join(parts)


def unpack_record(fields, line):
    "يقرأ سجلًا إلى قاموس بالأسماء."
    data = str(line or "")
    out = {}
    for field, offset in zip(fields, _offsets(fields)):
        raw = data[offset:offset + field["width"]]
        out[field["name"]] = raw.strip()
    return out


def unpack_tuple(fields, line):
    "يقرأ سجلًا إلى قائمة قيم بالترتيب."
    record = unpack_record(fields, line)
    return [record[f["name"]] for f in fields]


def pack_table(fields, rows, header=True):
    "يكتب عدة صفوف؛ مع سطر رؤوس بالأسماء اختياريًا."
    lines = []
    if header:
        names = [f["name"] for f in fields]
        lines.append(pack_record(fields, names))
    for row in rows:
        lines.append(pack_record(fields, row))
    return "\n".join(lines) + ("\n" if lines else "")


def unpack_table(fields, text, skip_header=True):
    "يقرأ جدولًا كاملًا إلى قائمة قواميس."
    records = []
    lines = [ln for ln in str(text or "").splitlines() if ln.strip()]
    start = 1 if (skip_header and lines) else 0
    for line in lines[start:]:
        records.append(unpack_record(fields, line))
    return records


def validate_line(fields, line):
    "يتحقق من طول سطر يساوي العرض الكلي؛ يرجع (صحة، الطول)."
    length = len(str(line or "").rstrip("\n"))
    return length == total_width(fields), length


def pad_line(fields, line):
    "يكمل سطرًا قصيرًا بمسافات حتى العرض الكلي."
    target = total_width(fields)
    text = str(line or "").rstrip("\n")
    if len(text) > target:
        return text[:target]
    return text.ljust(target)


def format_report(fields, rows, title=""):
    "تقرير نصي: عنوان، رؤوس، خط فاصل، صفوف."
    lines = []
    if title:
        lines.append(title)
    names = [f["name"] for f in fields]
    header_line = pack_record(fields, names)
    lines.append(header_line)
    lines.append("-" * total_width(fields))
    for row in rows:
        lines.append(pack_record(fields, row))
    return "\n".join(lines)


__all__ = [
    "define_fields", "total_width", "pack_record", "unpack_record",
    "unpack_tuple", "pack_table", "unpack_table", "validate_line",
    "pad_line", "format_report",
]
