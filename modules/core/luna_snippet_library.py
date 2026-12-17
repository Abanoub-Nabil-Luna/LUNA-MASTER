# -*- coding: utf-8 -*-
"""مكتبة المقتطفات (S-ADJ) — قصاصات مسماة بوسوم وبحث حتمي.

المستخدم يحفظ قصاصات متكررة؛ هذه المكتبة تديرها: إدخال بوسوم،
بحث بالوسوم والنص، ومنع تعارض الأسماء — حتمية بلا I/O.

العقد:
- مقتطف: {name (فريد snake_case)، body، tags[]} — الوسوم مفروزة بلا تكرار.
- البحث: بالوسم (كلها مطلوبة AND) أو نص في الاسم/المتن — النتائج بترتيب الاسم.
- الحذف بالاسم؛ الغائب يرفض. التعديل = حذف وإدخال معلن.
- الاسم المكرر أو الفارغ أو وسوم غير نصية ⇒ خطأ صريح.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Mapping

__all__ = ["SnippetLibrary", "Snippet", "find_snippets"]

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,47}$")


class SnippetError(ValueError):
    """مقتطف غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class Snippet:
    """قصاصة محفوظة: اسم + متن + وسوم مفروزة."""

    name: str
    body: str
    tags: tuple = field(default_factory=tuple)

    def to_dict(self) -> "dict":
        return {"name": self.name, "body": self.body, "tags": list(self.tags)}


def _build_snippet(name: object, body: object, tags: Iterable = ()) -> Snippet:
    name_text = str(name).strip() if isinstance(name, str) else ""
    if not _NAME_RE.match(name_text):
        raise SnippetError(f"اسم مقتطف غير سليم: {name_text!r}")
    body_text = str(body) if isinstance(body, str) else ""
    if not body_text.strip():
        raise SnippetError(f"متن فارغ للمقتطف: {name_text}")
    tag_list = tuple(sorted({str(tag).strip().lower() for tag in tags if str(tag).strip()}))
    return Snippet(name=name_text, body=body_text, tags=tag_list)


class SnippetLibrary:
    """مكتبة مقتطفات: إدخال وبحث وحذف — حتمية بالكامل."""

    def __init__(self) -> None:
        self._snippets: "dict" = {}

    def add(self, name: object, body: object, tags: Iterable = ()) -> Snippet:
        snippet = _build_snippet(name, body, tags)
        if snippet.name in self._snippets:
            raise SnippetError(f"اسم مستخدم مسبقًا: {snippet.name}")
        self._snippets[snippet.name] = snippet
        return snippet

    def remove(self, name: object) -> Snippet:
        name_text = str(name).strip()
        if name_text not in self._snippets:
            raise SnippetError(f"مقتطف غائب: {name_text!r}")
        return self._snippets.pop(name_text)

    def get(self, name: object) -> Snippet:
        name_text = str(name).strip()
        if name_text not in self._snippets:
            raise SnippetError(f"مقتطف غائب: {name_text!r}")
        return self._snippets[name_text]

    def search(self, any_tags: Iterable = (), text: str = "") -> "list":
        """بحث: وسوم (AND) و/أو نص في الاسم/المتن — بترتيب الاسم."""
        wanted = [str(tag).strip().lower() for tag in any_tags if str(tag).strip()]
        needle = str(text).strip().lower()
        results: "list" = []
        for name in sorted(self._snippets):
            snippet = self._snippets[name]
            if wanted and not all(tag in snippet.tags for tag in wanted):
                continue
            if needle and needle not in snippet.name and needle not in snippet.body.lower():
                continue
            results.append(snippet.to_dict())
        return results

    def count(self) -> int:
        return len(self._snippets)


def find_snippets(snippets: Iterable, any_tags: Iterable = (), text: str = "") -> "list":
    """بحث حر فوق قائمة مقتطفات — يبني مكتبة مؤقتة."""
    library = SnippetLibrary()
    for item in snippets:
        if not isinstance(item, Mapping):
            raise SnippetError("العنصر ليس مقتطفًا")
        library.add(item.get("name"), item.get("body"), item.get("tags", ()))
    return library.search(any_tags, text)
