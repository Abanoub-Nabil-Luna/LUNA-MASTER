"""luna_escape_html — ترميز وفك ترميز HTML.

كيانات أساسية فقط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ENTITIES = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#x27;",
}

REVERSE = {
        "&amp;": "&",
        "&lt;": "<",
        "&gt;": ">",
        "&quot;": '"',
        "&#x27;": "'",
        "&#39;": "'",
        "&apos;": "'",
        "&nbsp;": " ",
}


def escape_html(text):
        "يرمّز المحارف الخطرة."
        out = str(text)
        for char, entity in ENTITIES.items():
                out = out.replace(char, entity)
        return out


def unescape_html(text):
        "يفك الكيانات المعروفة."
        out = str(text)
        for entity, char in REVERSE.items():
                out = out.replace(entity, char)
        return out


def escape_attr(text):
        "ترميز لسياق السمة."
        return escape_html(text).replace("\n", "&#10;").replace("\t", "&#9;")


def strip_tags(text):
        "يزيل الوسوم ببساطة."
        out = []
        depth = 0
        for char in str(text):
                if char == "<":
                        depth += 1
                elif char == ">":
                        depth = max(0, depth - 1)
                elif depth == 0:
                        out.append(char)
        return "".join(out)


def is_escaped(text):
        "هل يحتوي كيانات مرمّزة؟"
        return any(entity in str(text) for entity in REVERSE)


def escape_text_node(text):
        "ترميز لعقد نصية دون علامات التنصيص."
        out = str(text)
        for char in ("&", "<", ">"):
                out = out.replace(char, ENTITIES[char])
        return out


__all__ = [
        "escape_html", "unescape_html", "escape_attr", "strip_tags",
        "is_escaped", "escape_text_node",
]
