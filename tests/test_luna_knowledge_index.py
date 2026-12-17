"""اختبارات الفهرس المعرفي: إدخال محقق، إخلاء LRU، واسترجاع مرتب شفاف."""

import pytest

from modules.core.luna_knowledge_index import (
    KnowledgeIndex,
    KnowledgeIndexError,
    render_index_summary,
)


class FakeClock:
    """ساعة مزيفة متحركة يدويًا."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _note(note_id="n1", title="ملاحظة أولى", body="نص الملاحظة", tags=("عام",), created_ms=10, **overrides):
    data = {"note_id": note_id, "title": title, "body": body, "tags": list(tags),
            "created_ms": created_ms, "source": "اختبار"}
    data.update(overrides)
    return data


# -- الإدخال والتحقق ----------------------------------------------------------

def test_ingest_valid_note_and_summary():
    index = KnowledgeIndex()
    note = index.ingest(_note())
    assert note.note_id == "n1"
    assert len(index) == 1
    assert index.summary() == {"total": 1, "tags": 1}


def test_duplicate_id_and_duplicate_content_rejected():
    index = KnowledgeIndex()
    index.ingest(_note())
    with pytest.raises(KnowledgeIndexError) as err:
        index.ingest(_note(title="عنوان مختلف"))
    assert err.value.code == "note_id_duplicate"
    with pytest.raises(KnowledgeIndexError) as err:
        index.ingest(_note(note_id="n2"))
    assert err.value.code == "duplicate_content"


def test_validation_error_codes():
    cases = [
        (_note(note_id="  "), "note_id_invalid"),
        (_note(title=""), "title_invalid"),
        (_note(body=5), "body_invalid"),
        (_note(tags="عام"), "tags_invalid"),
        (_note(created_ms=-1), "created_ms_invalid"),
        (_note(tags=["عام", "عام", "  "]), None),  # التطهير يزيل التكرار والفراغ بلا خطأ
    ]
    for data, expected in cases:
        if expected is None:
            note = KnowledgeIndex().ingest(data)
            assert note.tags == ("عام",)
        else:
            with pytest.raises(KnowledgeIndexError) as err:
                KnowledgeIndex().ingest(data)
            assert err.value.code == expected


def test_tag_and_title_bounds():
    with pytest.raises(KnowledgeIndexError) as too_long:
        KnowledgeIndex().ingest(_note(tags=["س" * 41]))
    assert too_long.value.code == "tag_too_long"
    with pytest.raises(KnowledgeIndexError) as many:
        KnowledgeIndex().ingest(_note(tags=["وسم{}".format(i) for i in range(13)]))
    assert many.value.code == "too_many_tags"


# -- الإخلاء والاستخدام الأخير ------------------------------------------------

def test_capacity_eviction_is_lru():
    clock = FakeClock()
    index = KnowledgeIndex(clock=clock)
    for i in range(3):
        index.ingest(_note(note_id="n{}".format(i), title="عنوان {}".format(i), created_ms=i))
        clock.advance(1)
    index.get("n0")          # n0 يصبح الأحدث استخدامًا
    clock.advance(1)
    index.ingest(_note(note_id="n3", title="عنوان 3", created_ms=3))
    assert len(index) == 3
    with pytest.raises(KnowledgeIndexError):
        index.get("n1")      # الأقدم استخدامًا أُزيح
    assert index.get("n0")   # البقاء لمن لمس مؤخرًا


def test_remove_cleans_tag_index():
    index = KnowledgeIndex()
    index.ingest(_note(tags=["أ", "ب"]))
    index.remove("n1")
    assert index.summary() == {"total": 0, "tags": 0}
    with pytest.raises(KnowledgeIndexError) as err:
        index.remove("n1")
    assert err.value.code == "note_unknown"


# -- الاسترجاع ----------------------------------------------------------------

def test_recall_scoring_order_tag_title_body():
    clock = FakeClock()
    index = KnowledgeIndex(clock=clock)
    index.ingest(_note(note_id="body-only", title="عنوان بعيد", body="ذكرنا الشبكة مرة", created_ms=1))
    index.ingest(_note(note_id="title-hit", title="دليل الشبكة", body="لا شيء", created_ms=2))
    index.ingest(_note(note_id="tag-hit", title="بعيد تمامًا", body="لا شيء أيضًا", tags=("الشبكة",), created_ms=3))
    hits = index.recall("الشبكة")
    order = [hit.note.note_id for hit in hits]
    assert order == ["tag-hit", "title-hit", "body-only"]
    assert hits[0].score == 3 and hits[0].matched_by == ("tag",)
    assert hits[1].matched_by == ("title",) and hits[1].score == 2


def test_recall_recency_tiebreak_and_empty_and_bounds():
    index = KnowledgeIndex()
    index.ingest(_note(note_id="old", title="موضوع مشترك", created_ms=1))
    index.ingest(_note(note_id="new", title="موضوع مشترك آخر", created_ms=5))
    hits = index.recall("موضوع")
    assert [hit.note.note_id for hit in hits] == ["new", "old"]
    assert index.recall("   ") == ()
    with pytest.raises(KnowledgeIndexError) as too_long:
        index.recall("س" * 201)
    assert too_long.value.code == "query_too_long"
    with pytest.raises(KnowledgeIndexError):
        index.recall(5)  # type: ignore[arg-type]


def test_notes_with_tag_sorted_and_unknown_tag_empty():
    index = KnowledgeIndex()
    index.ingest(_note(note_id="b", tags=["مشترك"]))
    index.ingest(_note(note_id="a", tags=["مشترك"]))
    assert [note.note_id for note in index.notes_with_tag("مشترك")] == ["a", "b"]
    assert index.notes_with_tag("غير موجود") == ()


# -- العرض الحتمي -------------------------------------------------------------

def test_render_summary_deterministic_arabic():
    index = KnowledgeIndex()
    index.ingest(_note())
    once = render_index_summary(index)
    assert once == render_index_summary(index)
    assert once == "الفهرس المعرفي — ملاحظات: 1 | وسوم: 1"
    with pytest.raises(KnowledgeIndexError):
        render_index_summary("nope")  # type: ignore[arg-type]
