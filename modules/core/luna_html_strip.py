"""luna_html_strip — تنظيف HTML إلى نص.

إزالة وسوم وكيانات وسكربت. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BLOCK_TAGS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}


def extract_tag_names(text):
        "أسماء الوسوم بالترتيب."
        names = []
        text = str(text)
        index = 0
        while index < len(text):
                open_index = text.find("<", index)
                if open_index == -1:
                        break
                close_index = text.find(">", open_index)
                if close_index == -1:
                        break
                inner = text[open_index + 1:close_index].strip()
                if inner.startswith("/"):
                        inner = inner[1:]
                name = inner.split()[0] if inner.split() else ""
                name = name.split("/")[0].lower()
                if name:
                        names.append(name)
                index = close_index + 1
        return names


def remove_script_and_style(text):
        "يحذف كتل السكربت والتنسيق كاملة."
        out = str(text)
        for tag_name in ("script", "style"):
                lower = out.lower()
                while True:
                        start = lower.find("<" + tag_name)
                        if start == -1:
                                break
                        end = lower.find("</" + tag_name, start)
                        if end == -1:
                                out = out[:start]
                                break
                        close = lower.find(">", end)
                        out = out[:start] + out[close + 1:]
                        lower = out.lower()
        return out


def strip_to_text(text, block_breaks=True):
        "يحول HTML إلى نص مقروء."
        text = remove_script_and_style(text)
        if block_breaks:
                for tag_name in BLOCK_TAGS:
                        text = text.replace("<" + tag_name, "\n<" + tag_name)
                        text = text.replace("</" + tag_name + ">", "</" + tag_name + ">\n")
        text = strip_tags_raw(text)
        text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        lines = [line.strip() for line in text.splitlines()]
        return "\n".join(line for line in lines if line)


def strip_tags_raw(text):
        "إزالة وسوم خام."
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


def tag_count(text, tag_name):
        "عدد مرات وسم معين."
        return extract_tag_names(str(text)).count(str(tag_name).lower())


def has_dangerous_content(text):
        "يكشف سكربت أو أحداثًا خطرة."
        lower = str(text).lower()
        return "<script" in lower or "javascript:" in lower or "onerror=" in lower


__all__ = [
        "extract_tag_names", "remove_script_and_style", "strip_to_text",
        "strip_tags_raw", "tag_count", "has_dangerous_content",
]
