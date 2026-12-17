"""Bounded knowledge-note index — digital second brain utilities (system #22).

Pure in-memory utilities for LUNA's digital second brain: ingest validated
notes, keep a bounded inverted tag index, and answer recall queries with a
transparent scoring order. لا تخزين قرص ولا شبكة ولا ارتباط بذاكرة الحوار —
هذه أدوات فهرسة صرفة تستهلكها الطبقات الأعلى.

Design:
- KnowledgeNote: ملاحظة مجمّدة بعنوان ومتن ووسوم ومصدر وطابع زمني؛
- ingest: تحقق صارم (معرف فريد، وسوم ضمن سقف، متن ضمن سقف)، وكرر المحتوى
  يُرفض ببصمة SHA-256؛
- فهرس وسوم مقلوب محدود بذاكرة LRUA (أحدث استخدام يُبقي الملاحظة حية)؛
- recall(query): ترتيب شفاف — تطابق وسم يفوق تطابق عنوان يفوق تطابق متن،
  ثم الأحدث زمنيًا؛ النتائج مقيدة بسقف؛
- summary()/render_index(): ملخص عربي حتمي.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Iterable, Mapping

# حدود صارمة لعقل ثانٍ مضبوط الذاكرة.
_MAX_NOTES = 2000
_MAX_TAGS_PER_NOTE = 12
_MAX_TITLE = 160
_MAX_BODY = 8000
_MAX_TAG = 40
_MAX_RESULTS = 50
_MAX_QUERY = 200


class KnowledgeIndexError(ValueError):
    """خطأ استخدام فهرس المعرفة: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class KnowledgeNote:
    """ملاحظة معرفية مجمّدة قابلة للفهرسة."""

    note_id: str
    title: str
    body: str
    tags: tuple[str, ...] = ()
    created_ms: int = 0
    source: str = "unknown"

    @property
    def content_digest(self) -> str:
        """بصمة المحتوى لكشف التكرار (عنوان + متن)."""
        digest_input = self.title + "\n" + self.body
        return hashlib.sha256(digest_input.encode("utf-8")).hexdigest()


def _clean_tags(raw_tags: Iterable[str]) -> tuple[str, ...]:
    """يطهر الوسوم: شطب المسافات، حذف الفراغ، إزالة التكرار مع الحفاظ على الترتيب."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for tag in raw_tags:
        if not isinstance(tag, str):
            raise KnowledgeIndexError("tag_invalid", "الوسوم يجب أن تكون نصوصًا")
        tag = tag.strip()
        if not tag:
            continue
        if len(tag) > _MAX_TAG:
            raise KnowledgeIndexError("tag_too_long", "الوسم أطول من السقف: " + str(_MAX_TAG))
        if tag not in seen:
            seen.add(tag)
            cleaned.append(tag)
    if len(cleaned) > _MAX_TAGS_PER_NOTE:
        raise KnowledgeIndexError("too_many_tags", "الوسوم تتجاوز السقف: " + str(_MAX_TAGS_PER_NOTE))
    return tuple(cleaned)


def note_from_mapping(data: Mapping, default_created_ms: int | None = None) -> KnowledgeNote:
    """يبني ملاحظة من قاموس مع تحقق صارم، أو يرفع خطأ برمز واضح."""
    if not isinstance(data, Mapping):
        raise KnowledgeIndexError("note_not_object", "الملاحظة يجب أن تكون قاموسًا")
    note_id = data.get("note_id")
    if not isinstance(note_id, str) or not note_id.strip():
        raise KnowledgeIndexError("note_id_invalid", "معرف الملاحظة يجب أن يكون نصًا غير فارغ")
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise KnowledgeIndexError("title_invalid", "العنوان يجب أن يكون نصًا غير فارغ")
    if len(title) > _MAX_TITLE:
        raise KnowledgeIndexError("title_too_long", "العنوان أطول من السقف: " + str(_MAX_TITLE))
    body = data.get("body", "")
    if not isinstance(body, str):
        raise KnowledgeIndexError("body_invalid", "المتن يجب أن يكون نصًا")
    if len(body) > _MAX_BODY:
        raise KnowledgeIndexError("body_too_long", "المتن أطول من السقف: " + str(_MAX_BODY))
    raw_tags = data.get("tags", ())
    if not isinstance(raw_tags, (list, tuple)):
        raise KnowledgeIndexError("tags_invalid", "الوسوم يجب أن تكون قائمة")
    created = data.get("created_ms", default_created_ms if default_created_ms is not None else 0)
    if not isinstance(created, int) or isinstance(created, bool) or created < 0:
        raise KnowledgeIndexError("created_ms_invalid", "الطابع الزمني يجب أن يكون عددًا صحيحًا غير سالب")
    source = data.get("source", "unknown")
    if not isinstance(source, str) or not source:
        raise KnowledgeIndexError("source_invalid", "المصدر يجب أن يكون نصًا غير فارغ")
    return KnowledgeNote(
        note_id=note_id.strip(),
        title=title.strip(),
        body=body,
        tags=_clean_tags(raw_tags),
        created_ms=created,
        source=source,
    )


@dataclass(frozen=True)
class RecallHit:
    """نتيجة استرجاع: الملاحظة + أسباب الترتيب الرمزية."""

    note: KnowledgeNote
    score: int
    matched_by: tuple[str, ...]


class KnowledgeIndex:
    """فهرس معرفي محدود: إدخال، وسوم مقلوبة، واسترجاع مرتب شفاف."""

    def __init__(self, clock=time.time) -> None:
        self._clock = clock
        self._notes: dict[str, KnowledgeNote] = {}
        self._digests: dict[str, str] = {}
        self._tag_index: dict[str, set[str]] = {}
        self._last_access: dict[str, float] = {}

    # -- الإدخال ---------------------------------------------------------------

    def ingest(self, data: Mapping) -> KnowledgeNote:
        """يُدخل ملاحظة جديدة؛ التكرار بالبصمة والمعرف المكرر يُرفضان."""
        note = note_from_mapping(data, default_created_ms=int(self._clock() * 1000))
        if note.note_id in self._notes:
            raise KnowledgeIndexError("note_id_duplicate", "المعرف مُدخل سابقًا: " + note.note_id)
        digest = note.content_digest
        if digest in self._digests:
            raise KnowledgeIndexError("duplicate_content", "محتوى مكرر يعود للملاحظة: " + self._digests[digest])
        if len(self._notes) >= _MAX_NOTES:
            self._evict_one()
        self._notes[note.note_id] = note
        self._digests[digest] = note.note_id
        for tag in note.tags:
            self._tag_index.setdefault(tag, set()).add(note.note_id)
        self._touch(note.note_id)
        return note

    def _evict_one(self) -> None:
        """يفضي الأقل استخدامًا مؤخرًا؛ الفهرس الفارغ عمليًا لا يصل هنا."""
        if not self._last_access:
            raise KnowledgeIndexError("capacity_full", "الفهرس ممتلئ ولا مرشح للإخلاء")
        victim = min(self._last_access, key=lambda note_id: self._last_access[note_id])
        self.remove(victim)

    def remove(self, note_id: str) -> None:
        """يزيل ملاحظة ووسومها من الفهرس المقلوب."""
        if note_id not in self._notes:
            raise KnowledgeIndexError("note_unknown", "لا ملاحظة بهذا المعرف: " + note_id)
        note = self._notes.pop(note_id)
        digest = note.content_digest
        if self._digests.get(digest) == note_id:
            del self._digests[digest]
        for tag in note.tags:
            bucket = self._tag_index.get(tag)
            if bucket is not None:
                bucket.discard(note_id)
                if not bucket:
                    del self._tag_index[tag]
        self._last_access.pop(note_id, None)

    def _touch(self, note_id: str) -> None:
        self._last_access[note_id] = self._clock()

    # -- الاستعلام -------------------------------------------------------------

    def get(self, note_id: str) -> KnowledgeNote:
        """يجلب ملاحظة بالمعرف ويجدد استخدامها الأخير."""
        if note_id not in self._notes:
            raise KnowledgeIndexError("note_unknown", "لا ملاحظة بهذا المعرف: " + note_id)
        self._touch(note_id)
        return self._notes[note_id]

    def notes_with_tag(self, tag: str) -> tuple[KnowledgeNote, ...]:
        """ملاحظات وسم واحد بترتيب الإدخال الحتمي (حسب المعرف)."""
        if not isinstance(tag, str):
            raise KnowledgeIndexError("tag_invalid", "الوسم يجب أن يكون نصًا")
        ids = self._tag_index.get(tag.strip(), set())
        return tuple(self._notes[note_id] for note_id in sorted(ids))

    def recall(self, query: str) -> tuple[RecallHit, ...]:
        """استرجاع مرتب شفاف: وسم (3) ثم عنوان (2) ثم متن (1)، ثم الأحدث."""
        if not isinstance(query, str):
            raise KnowledgeIndexError("query_invalid", "الاستعلام يجب أن يكون نصًا")
        needle = query.strip()
        if not needle:
            return ()
        if len(needle) > _MAX_QUERY:
            raise KnowledgeIndexError("query_too_long", "الاستعلام أطول من السقف: " + str(_MAX_QUERY))
        needle_lower = needle.casefold()
        hits: list[RecallHit] = []
        for note in self._notes.values():
            score = 0
            matched: list[str] = []
            if any(needle_lower == tag.casefold() for tag in note.tags):
                score += 3
                matched.append("tag")
            elif any(needle_lower in tag.casefold() for tag in note.tags):
                score += 2
                matched.append("tag_partial")
            if needle_lower in note.title.casefold():
                score += 2
                matched.append("title")
            if needle_lower in note.body.casefold():
                score += 1
                matched.append("body")
            if score > 0:
                self._touch(note.note_id)
                hits.append(RecallHit(note=note, score=score, matched_by=tuple(matched)))
        hits.sort(key=lambda hit: (-hit.score, -hit.note.created_ms, hit.note.note_id))
        return tuple(hits[:_MAX_RESULTS])

    # -- الحالة ----------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._notes)

    def summary(self) -> dict[str, int]:
        """ملخص عددي حتمي للفهرس."""
        return {"total": len(self._notes), "tags": len(self._tag_index)}


def render_index_summary(index: KnowledgeIndex) -> str:
    """يرندر ملخص الفهرس عربيًا بشكل حتمي."""
    if not isinstance(index, KnowledgeIndex):
        raise KnowledgeIndexError("index_invalid", "المُرندَر يجب أن يكون KnowledgeIndex")
    summary = index.summary()
    return "الفهرس المعرفي — ملاحظات: " + str(summary["total"]) + " | وسوم: " + str(summary["tags"])


__all__ = [
    "KnowledgeIndexError",
    "KnowledgeNote",
    "RecallHit",
    "KnowledgeIndex",
    "note_from_mapping",
    "render_index_summary",
]
