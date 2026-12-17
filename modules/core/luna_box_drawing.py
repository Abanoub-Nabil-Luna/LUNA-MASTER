"""luna_box_drawing — صناديق وجداول ASCII/يونيكود مرسومة.

حدود بأربعة أنماط ومحاذاة عربية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STYLES = {
    "unicode": {"tl": "┌", "tr": "┐", "bl": "└", "br": "┘",
                "h": "─", "v": "│", "ml": "├", "mr": "┤", "cross": "┼"},
    "ascii": {"tl": "+", "tr": "+", "bl": "+", "br": "+",
              "h": "-", "v": "|", "ml": "+", "mr": "+", "cross": "+"},
    "double": {"tl": "╔", "tr": "╗", "bl": "╚", "br": "╝",
               "h": "═", "v": "║", "ml": "╠", "mr": "╣", "cross": "╬"},
    "round": {"tl": "╭", "tr": "╮", "bl": "╰", "br": "╯",
              "h": "─", "v": "│", "ml": "├", "mr": "┤", "cross": "┼"},
}


def visible_width(text):
    "عرض ظاهري بتجاهل أكواد ANSI."
    import re as _re
    clean = _re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", str(text or ""))
    return len(clean)


def box(text, style="unicode", padding=1, title=None):
    "يرسم صندوقًا حول نص."
    chars = _style(style)
    lines = str(text or "").split("\n")
    pad = " " * padding
    inner_width = max(visible_width(l) for l in lines) + padding * 2
    top = chars["tl"] + chars["h"] * inner_width + chars["tr"]
    bottom = chars["bl"] + chars["h"] * inner_width + chars["br"]
    out = [top]
    if title:
        title_width = visible_width(title)
        rest = inner_width - title_width - 2
        out.append(chars["v"] + " " + title + " " + " " * max(rest, 0) + chars["v"])
        out.append(chars["ml"] + chars["h"] * inner_width + chars["mr"])
    for line in lines:
        fill = inner_width - visible_width(line) - padding * 2
        out.append(chars["v"] + pad + line + " " * max(fill, 0) + pad + chars["v"])
    out.append(bottom)
    return "\n".join(out)


def _style(name):
    if name not in STYLES:
        raise ValueError("unknown style: " + str(name))
    return STYLES[name]


def table(rows, headers=None, style="unicode", align_right_numbers=True):
    "يرسم جدولًا بأعمدة مضبوطة."
    chars = _style(style)
    if headers:
        all_rows = [headers] + [list(r) for r in rows]
    else:
        all_rows = [list(r) for r in rows]
    if not all_rows:
        return ""
    col_count = max(len(r) for r in all_rows)
    widths = [0] * col_count
    for row in all_rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], visible_width(str(cell)))
    def render_row(row, first=False, last=False):
        cells = []
        for i in range(col_count):
            cell = str(row[i]) if i < len(row) else ""
            width = widths[i]
            if align_right_numbers and _is_number(cell):
                cell = cell.rjust(width)
            else:
                cell = cell.ljust(width)
            cells.append(" " + cell + " ")
        line = chars["v"] + chars["v"].join(cells) + chars["v"]
        return line
    separator = (chars["ml"] + chars["cross"].join(chars["h"] * (w + 2) for w in widths) + chars["mr"])
    top = chars["tl"] + chars["cross"].join(chars["h"] * (w + 2) for w in widths) + chars["tr"]
    bottom = chars["bl"] + chars["cross"].join(chars["h"] * (w + 2) for w in widths) + chars["br"]
    out = [top]
    if headers:
        out.append(render_row(headers))
        out.append(separator)
    body = [list(r) for r in rows]
    for index, row in enumerate(body):
        out.append(render_row(row))
    if not body:
        out.append(separator)
    out.append(bottom)
    return "\n".join(out)


def _is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def separator(width, style="unicode"):
    "خط فاصل أفقي."
    chars = _style(style)
    return chars["h"] * int(width)


def progress_frame(done, total, width=20, style="ascii"):
    "إطار تقدم داخل صندوق."
    if total <= 0:
        raise ValueError("total must be positive")
    chars = _style(style)
    filled = int(done / total * width)
    bar = "#" * filled + "-" * (width - filled)
    return box(bar + " " + str(done) + "/" + str(total), style=style, padding=1)


__all__ = [
    "STYLES", "visible_width", "box", "table", "separator",
    "progress_frame",
]
