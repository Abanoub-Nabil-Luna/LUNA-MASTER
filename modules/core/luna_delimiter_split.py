"""luna_delimiter_split — تقسيم محددات.

تقسيم نص بمحددات متعددة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def split_any(text, delimiters):
        "يقسم بأي محدد من المجموعة."
        text = str(text)
        if not delimiters:
                return [text] if text else []
        result = [text]
        for delimiter in delimiters:
                nxt = []
                for piece in result:
                        nxt.extend(piece.split(str(delimiter)))
                result = nxt
        return [piece for piece in result if piece != ""]


def split_keep_empty(text, delimiter):
        "يقسم مع إبقاء الفراغات."
        return str(text).split(str(delimiter))


def split_maxsplit(text, delimiter, maxsplit):
        "يقس بعدد أقصى من القطع."
        maxsplit = int(maxsplit)
        if maxsplit < 0:
                raise ValueError("maxsplit must be >= 0")
        return str(text).split(str(delimiter), maxsplit)


def split_pairs(text, pair_delimiter, item_delimiter):
        "يفكك أزواج مفتاح:قيمة."
        pairs = {}
        for item in split_any(text, [pair_delimiter]):
            if item_delimiter in item:
                key, value = item.split(str(item_delimiter), 1)
                pairs[key.strip()] = value.strip()
        return pairs


def join_with(items, delimiter):
        "يجمع بمحدد."
        return str(delimiter).join(str(item) for item in items)


__all__ = [
        "split_any", "split_keep_empty", "split_maxsplit",
        "split_pairs", "join_with",
]
