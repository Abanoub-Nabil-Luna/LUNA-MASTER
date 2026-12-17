"""luna_quote_text — تنسيق الاقتباسات النصية.

اقتباسات وطباعة عادلة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def quote_block(text, author=None, marker="> "):
        "يصنع كتلة اقتباس بلوحات."
        lines = str(text).splitlines() or [""]
        out = [marker + line for line in lines]
        if author:
                out.append(marker + "— " + str(author))
        return "\n".join(out)


def wrap_in_quotes(text, mark='"'):
        "يغلف النص بعلامتي اقتباس."
        return str(mark) + str(text) + str(mark)


def strip_quotes(text):
        "يزيل الاقتباس الخارجي إن وُجد."
        text = str(text).strip()
        for pair in ('"', "'", "\u00ab\u00bb"):
                if len(pair) == 2 and text.startswith(pair[0]) and text.endswith(pair[1]) and len(text) >= 2:
                        return text[1:-1]
        return text


def nested_quotes_level(text):
        "مستوى التداخل بين علامتي التنصيص."
        level = 0
        best = 0
        for char in str(text):
                if char == '"':
                        level += 1
                        best = max(best, level)
                        if level > 1:
                                level = 0
        return best


def attribution_line(author, source=None):
        "سطر نسب الاقتباس."
        author = str(author)
        if source:
                return "— " + author + "، " + str(source)
        return "— " + author


def indent_block(text, pad="    "):
        "يزاحف كل أسطر النص."
        return "\n".join(pad + line for line in str(text).splitlines())


def outdent_block(text, pad="    "):
        "يزيل زحفة بادئة إن وُجدت."
        lines = []
        for line in str(text).splitlines():
                if line.startswith(pad):
                        lines.append(line[len(pad):])
                else:
                        lines.append(line)
        return "\n".join(lines)


def quote_of_the_day(quotes, seed=None):
        "يختار اقتباسًا بطريقة حتمية."
        quotes = list(quotes)
        if not quotes:
                raise ValueError("no quotes provided")
        if seed is None:
                return quotes[0]
        return quotes[int(seed) % len(quotes)]


__all__ = [
        "quote_block", "wrap_in_quotes", "strip_quotes",
        "nested_quotes_level", "attribution_line", "indent_block",
        "outdent_block", "quote_of_the_day",
]
