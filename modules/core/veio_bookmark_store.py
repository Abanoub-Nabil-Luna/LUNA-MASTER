# -*- coding: utf-8 -*-
"""مخزن العلامات المرجعية (S-ADJ) — علامات على مواضع بملاحظات.

المرجع يحدد مواضع مهمة في مستندات؛ هذا المخزن يدير علامات
(مستند، موضع، ملاحظة) مع منع التكرار في نفس الموضع، وبحث
بالمستند والملاحظة — حتمي بلا I/O.

العقد:
- العلامة: {doc_id، position (≥0)، note (تختصر لـ 140)}.
- نفس (مستند، موضع) مرة ثانية ⇒ خطأ صريح (حدّث الملاحظة بدلًا من ذلك).
- الحذف بالمعرف التسلسلي؛ الغائب يرفض.
- البحث: بمستند (بترتيب الموضع) أو نص في الملاحظة (بترتيب الإدراج).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["BookmarkStore", "Bookmark", "MAX_NOTE_LENGTH"]

MAX_NOTE_LENGTH = 140


class BookmarkError(ValueError):
    """علامة غير صالحة — رسائل عربية."""


@dataclass(frozen=True)
class Bookmark:
    """علامة مرجعية: معرف تسلسلي + موضع + ملاحظة مختصرة."""

    bookmark_id: int
    doc_id: str
    position: int
    note: str

    def to_dict(self) -> "dict":
        return {"id": self.bookmark_id, "doc_id": self.doc_id,
                "position": self.position, "note": self.note}


class BookmarkStore:
    """مخزن علامات: إدراج وبحث وحذف — حتمي بالكامل."""

    def __init__(self) -> None:
        self._bookmarks: "list" = []
        self._positions: "set" = set()
        self._next_id = 1

    def add(self, doc_id: object, position: object, note: object = "") -> Bookmark:
        """يضيف علامة — التكرار في نفس الموضع يرفض."""
        doc_text = str(doc_id).strip() if isinstance(doc_id, str) else ""
        if not doc_text:
            raise BookmarkError("معرف المستند مطلوب")
        if not isinstance(position, int) or isinstance(position, bool) or position < 0:
            raise BookmarkError(f"الموضع عدد غير سالب: {position!r}")
        if (doc_text, position) in self._positions:
            raise BookmarkError(f"علامة موجودة في {doc_text}@{position} — حدّثها بدلًا من الإضافة")
        note_text = str(note) if isinstance(note, str) else ""
        if len(note_text) > MAX_NOTE_LENGTH:
            note_text = note_text[:MAX_NOTE_LENGTH].rstrip() + "…"
        bookmark = Bookmark(bookmark_id=self._next_id, doc_id=doc_text,
                            position=position, note=note_text)
        self._next_id += 1
        self._bookmarks.append(bookmark)
        self._positions.add((doc_text, position))
        return bookmark

    def remove(self, bookmark_id: object) -> Bookmark:
        if not isinstance(bookmark_id, int) or isinstance(bookmark_id, bool):
            raise BookmarkError(f"معرف غير صالح: {bookmark_id!r}")
        for index, bookmark in enumerate(self._bookmarks):
            if bookmark.bookmark_id == bookmark_id:
                self._positions.discard((bookmark.doc_id, bookmark.position))
                return self._bookmarks.pop(index)
        raise BookmarkError(f"علامة غائبة: {bookmark_id}")

    def for_document(self, doc_id: object) -> "list":
        """علامات مستند بترتيب الموضع — الغائب يعيد قائمة فارغة مشروعة."""
        doc_text = str(doc_id).strip()
        matches = [bookmark for bookmark in self._bookmarks if bookmark.doc_id == doc_text]
        return [bookmark.to_dict() for bookmark in sorted(matches, key=lambda b: b.position)]

    def search_notes(self, needle: object) -> "list":
        """بحث نصي في الملاحظات — بترتيب الإدراج."""
        text = str(needle).strip().lower()
        if not text:
            raise BookmarkError("نص بحث فارغ")
        return [bookmark.to_dict() for bookmark in self._bookmarks
                if text in bookmark.note.lower()]

    def count(self) -> int:
        return len(self._bookmarks)
