# -*- coding: utf-8 -*-
"""اختبارات جسر Projects × الذاكرة الموحدة (بنود الإغلاق 27–51).

تغطي حقيقيًا وليس بالملفات فقط:
- استرجاع معلومات محادثات المشروع السابقة في محادثة جديدة (بعد إعادة تشغيل).
- عزل مساحة ذاكرة كل مشروع عن الآخر مع بقاء الذاكرة العامة للمستخدم.
- provenance: أصل كل معلومة (محادثة/مرفق/رابط/تعليمات) وتاريخها في كل نتيجة.
- البحث داخل مرفقات المشروع، وربط الروابط بمعلوماتها ومراجعها.
- الحذف والنسيان والتعديل والمزامنة عبر المخازن ذات الصلة.
- الاستمرارية على القرص بعد إعادة إنشاء المحرك (إغلاق التطبيق وفتحه).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from modules.core.features.projects_memory_bridge import (
    NAMESPACE_PREFIX,
    ORIGIN_ATTACHMENT,
    ORIGIN_CHAT,
    ORIGIN_LINK,
    ORIGIN_META,
    ORIGIN_REPLY,
    ProjectMemoryBridge,
    ProjectMemoryBridgeError,
    namespace_for,
    project_id_from_namespace,
)
from modules.core.features.veio_project_workspace import ProjectWorkspaceStore
from modules.core.memory.loky_memory_plus import SemanticMemory


def make_env(tmp_path: Path):
    """بيئة اختبار كاملة: مخزن مشاريع + ذاكرة موحدة + جسر — كلها في tmp."""
    store = ProjectWorkspaceStore(tmp_path / "veio-data")
    memory = SemanticMemory(tmp_path / "memory-root")
    bridge = ProjectMemoryBridge(store, memory)
    return store, memory, bridge


def add_project(store: ProjectWorkspaceStore, name: str, **kwargs) -> dict:
    return store.create_project(name, **kwargs)


def conversation_exchange(bridge: ProjectMemoryBridge, project_id: str,
                          conversation_id: str, user_text: str,
                          assistant_text: str = "") -> None:
    """محاكاة تبادل كامل داخل محادثة مرتبطة بمشروع (كما يفعل main.py)."""
    bridge.remember_exchange(project_id, conversation_id, user_text, role="user")
    if assistant_text:
        bridge.remember_exchange(project_id, conversation_id, assistant_text, role="assistant")


# ----------------------------------------------------------------- المساحات
def test_namespace_helpers_roundtrip_and_validation():
    assert namespace_for("abc-123") == f"{NAMESPACE_PREFIX}abc-123"
    assert project_id_from_namespace("project:abc-123") == "abc-123"
    assert project_id_from_namespace("personal") == ""
    assert project_id_from_namespace("project:") == ""
    with pytest.raises(ProjectMemoryBridgeError):
        namespace_for("")
    with pytest.raises(ProjectMemoryBridgeError):
        namespace_for("../escape")
    with pytest.raises(ProjectMemoryBridgeError):
        namespace_for("has space")


def test_memory_namespace_matches_project_metadata(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "متوافق")
    assert project["memory_namespace"] == namespace_for(project["id"])
    # الجسر يستخدم نفس القيمة المخزنة فعليًا في project.json
    on_disk = json.loads(
        (store.projects_root / project["id"] / "project.json").read_text(encoding="utf-8"))
    assert on_disk["memory_namespace"] == f"{NAMESPACE_PREFIX}{project['id']}"


# ------------------------------------------------- محرك: meta/get/annotate
def test_engine_add_stores_meta_and_get_item(tmp_path):
    _, memory, _ = make_env(tmp_path)
    result = memory.add("معلومة تجريبية للمصدر", kind="semantic", project="project:x",
                        source="chat", meta={"provenance": {"origin": "chat", "conversation_id": "c1"}})
    assert result["action"] == "added"
    item_id = result["item"]["id"]
    fetched = memory.get_item(item_id)
    assert fetched is not None
    assert fetched["meta"]["provenance"]["origin"] == "chat"
    assert fetched["meta"]["provenance"]["conversation_id"] == "c1"
    assert memory.get_item("nonexistent") is None
    assert memory.get_item("") is None


def test_engine_annotate_item_merges(tmp_path):
    _, memory, _ = make_env(tmp_path)
    result = memory.add("عنصر للتحديث", project="project:x",
                        meta={"provenance": {"origin": "chat"}})
    item_id = result["item"]["id"]
    updated = memory.annotate_item(item_id, {"provenance": {"edited_at": "2026-12-17T00:00:00+00:00"}})
    assert updated is not None
    assert updated["meta"]["provenance"]["origin"] == "chat"
    assert updated["meta"]["provenance"]["edited_at"] == "2026-12-17T00:00:00+00:00"
    assert memory.annotate_item("missing", {"a": 1}) is None
    assert memory.annotate_item(item_id, {}) is None


def test_engine_duplicate_action_merges_meta(tmp_path):
    _, memory, _ = make_env(tmp_path)
    first = memory.add("نفس النص المكرر بالظبط", project="project:x",
                       meta={"provenance": {"origin": "chat", "conversation_id": "c1"}})
    second = memory.add("نفس النص المكرر بالظبط", project="project:x",
                        meta={"provenance": {"origin": "chat", "conversation_id": "c2"}})
    assert first["action"] == "added"
    assert second["action"] == "duplicate"
    assert second["item"]["meta"]["provenance"]["conversation_id"] == "c2"


# --------------------------------- الهدف المحوري: محادثات → محادثة جديدة
def test_new_conversation_recalls_previous_project_conversations(tmp_path):
    """السيناريو المطلوب في بنود الإغلاق: مشروع بمحادثات سابقة، ومحادثة
    جديدة تسترجع معلوماتها عبر مساحة الذاكرة — بنفس المحرك الموحد."""
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "تقرير المبيعات", instructions="ركز على الربع الأخير")
    store.add_conversation(project["id"], "conv-1")
    store.add_conversation(project["id"], "conv-2")
    conversation_exchange(bridge, project["id"], "conv-1",
                          "ميزانية الحملة الإعلانية 45 ألف جنيه",
                          "تم، سجلت ميزانية الحملة 45 ألف جنيه")
    conversation_exchange(bridge, project["id"], "conv-2",
                          "العميل الرئيسي اسمه شركة النور للتجارة")

    # محادثة جديدة تمامًا (لا تسجيل قبلها) تسترجع الاثنين:
    recall = bridge.recall_block(project["id"], "إيه ميزانية الحملة والعميل الرئيسي؟", sync=False)
    assert recall, "المحادثة الجديدة لازم تسترجع من محادثات المشروع السابقة"
    assert "45 ألف" in recall
    assert "شركة النور" in recall
    # provenance ظاهر: كل معلومة موسومة بمحادثتها
    assert "conv-1" in recall and "conv-2" in recall

    # والبحث المباشر في مساحة المشروع يجيب العناصر ببياناتها
    hits = bridge.project_hits(project["id"], "ميزانية الحملة")
    assert hits
    assert any("45 ألف" in str(h.get("text", "")) for h in hits)
    origins = {(h.get("meta") or {}).get("provenance", {}).get("origin") for h in hits}
    assert origins <= {ORIGIN_CHAT, ORIGIN_REPLY}


def test_projects_memory_never_mix_between_projects(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    alpha = add_project(store, "ألفا")
    beta = add_project(store, "بيتا")
    store.add_conversation(alpha["id"], "alpha-conv-1")
    conversation_exchange(bridge, alpha["id"], "alpha-conv-1",
                          "الرمز الداخلي لألفا: صقر الجزيرة")

    # مشروع بيتا لا يرى شيئًا من ألفا إطلاقًا:
    assert bridge.project_hits(beta["id"], "صقر الجزيرة") == []
    assert "صقر الجزيرة" not in bridge.recall_block(beta["id"], "صقر الجزيرة", sync=False)

    # والمساحتان منفصلتان في المخزن الموحد نفسه:
    alpha_ns = namespace_for(alpha["id"])
    beta_ns = namespace_for(beta["id"])
    alpha_texts = [i["text"] for i in memory.list_items(project=alpha_ns, limit=100)]
    beta_texts = [i["text"] for i in memory.list_items(project=beta_ns, limit=100)]
    assert any("صقر الجزيرة" in t for t in alpha_texts)
    assert beta_texts == []


def test_global_user_memory_preserved_and_recalled(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "مشروع له ذاكرة عامة")
    # ذاكرة عامة للمستخدم (مساحة personal) — خارج أي مشروع:
    memory.add("اسم المستخدم أحمد ومقيم في القاهرة", kind="user", project="personal", source="user")
    store.add_conversation(project["id"], "conv-1")
    conversation_exchange(bridge, project["id"], "conv-1", "ميزانية المشروع 20 ألف")

    recall = bridge.recall_block(project["id"], "فين سكن احمد وميزانية المشروع كام؟", sync=False)
    assert "ميزانية المشروع 20 ألف" in recall          # من مساحة المشروع
    assert "أحمد" in recall and "من ذاكرتك العامة" in recall  # من الذاكرة العامة

    # حذف المشروع كاملًا لا يمس الذاكرة العامة أبدًا:
    assert bridge.purge_project(project["id"]) >= 1
    personal_items = memory.list_items(project="personal", limit=100)
    assert any("أحمد" in str(i.get("text", "")) for i in personal_items)


# ----------------------------------------------------------------- provenance
def test_provenance_origin_conversation_and_date_on_every_item(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "مصادر")
    store.add_conversation(project["id"], "conv-p-1")
    bridge.remember_exchange(project["id"], "conv-p-1", "قرار: تسليم المرحلة الأولى يوم الأحد")
    items = memory.list_items(project=namespace_for(project["id"]), limit=10)
    assert items
    for item in items:
        provenance = (item.get("meta") or {}).get("provenance", {})
        assert provenance.get("origin") == ORIGIN_CHAT
        assert provenance.get("conversation_id") == "conv-p-1"
        assert provenance.get("role") == "user"
        assert provenance.get("recorded_at"), "كل معلومة لازم ليها تاريخ تسجيل"
        assert item.get("created") and item.get("updated")


def test_remember_exchange_rejects_garbage(tmp_path):
    store, _, bridge = make_env(tmp_path)
    project = add_project(store, "حدود")
    with pytest.raises(ProjectMemoryBridgeError):
        bridge.remember_exchange("", "conv", "نص")
    assert bridge.remember_exchange(project["id"], "conv", "   ") is None
    assert bridge.remember_exchange(project["id"], "conv", "x") is None  # أقصر من اللازم


# ----------------------------------------------------------------- المرفقات
def test_attachment_content_indexed_searchable_and_provenanced(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "مرفقات")
    source = tmp_path / "عقد-الموردين.txt"
    lines = [f"بند رقم {i}: التزام المورد بالتسليم خلال {i} أيام عمل." for i in range(1, 40)]
    source.write_text("\n".join(lines) + "\nشرط الجزاءة: غرامة تأخير 2% لكل أسبوع.", encoding="utf-8")
    store.add_attachment(project["id"], source)

    result = bridge.index_attachment_content(project["id"], "عقد-الموردين.txt")
    assert result["indexed"] == result["chunks"] >= 2
    hits = bridge.project_hits(project["id"], "شرط الجزاءة غرامة تأخير")
    assert hits, "البحث داخل ملفات المشروع لازم يشتغل"
    hit = hits[0]
    provenance = (hit.get("meta") or {}).get("provenance", {})
    assert provenance.get("origin") == ORIGIN_ATTACHMENT
    assert provenance.get("attachment") == "عقد-الموردين.txt"
    assert provenance.get("relative_path") == "attachments/عقد-الموردين.txt"
    assert provenance.get("attachment_added_at")
    # الاسترجاع يظهر المرفق كمصدر:
    recall = bridge.recall_block(project["id"], "غرامة التأخير في العقد", sync=False)
    assert "عقد-الموردين.txt" in recall


def test_attachment_sync_indexes_new_and_forgots_removed(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "مزامنة المرفقات")
    source = tmp_path / "دليل-الاستخدام.txt"
    source.write_text("خطوة التشغيل الأولى: افتح لوحة التحكم ثم اختر المشروع.", encoding="utf-8")
    store.add_attachment(project["id"], source)

    stats = bridge.sync_project(project["id"])
    assert stats.get("attachments_indexed") == 1
    ns = namespace_for(project["id"])
    assert any("لوحة التحكم" in i["text"] for i in memory.list_items(project=ns, limit=50))

    # المزامنة الثانية بلا تغيير رخيصة ومتخطاة:
    assert bridge.sync_project(project["id"]).get("skipped") == "unchanged"

    # حذف المرفق من المشروع → المزامنة تنسى مقاطعه من الذاكرة:
    store.remove_attachment(project["id"], "دليل-الاستخدام.txt")
    stats = bridge.sync_project(project["id"])
    assert stats.get("attachments_forgotten", 0) >= 1
    assert memory.list_items(project=ns, limit=50) == [] or all(
        (i.get("meta") or {}).get("provenance", {}).get("origin") != ORIGIN_ATTACHMENT
        for i in memory.list_items(project=ns, limit=50))


def test_attachment_replacement_reindexes_fresh_content(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "استبدال المرفقات")
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("الإصدار القديم: السعر 100 جنيه.", encoding="utf-8")
    second.write_text("الإصدار الجديد: السعر 250 جنيهًا بعد التفاوض.", encoding="utf-8")
    store.add_attachment(project["id"], first, filename="السعر.txt")
    bridge.sync_project(project["id"])
    ns = namespace_for(project["id"])
    assert any("100 جنيه" in i["text"] for i in memory.list_items(project=ns, limit=50))

    store.add_attachment(project["id"], second, filename="السعر.txt", replace=True)
    bridge.sync_project(project["id"])
    texts = [i["text"] for i in memory.list_items(project=ns, limit=50)]
    assert any("250 جنيه" in t for t in texts), "المحتوى الجديد لازم يُفهرس"
    assert not any("100 جنيه" in t for t in texts), "المحتوى القديم لازم يُنسى"


def test_binary_and_oversized_attachments_not_indexed(tmp_path):
    store, _, bridge = make_env(tmp_path)
    project = add_project(store, "حماية المرفقات")
    binary = tmp_path / "برنامج.bin"
    binary.write_bytes(b"\x00\x01\x02binary-not-text")
    store.add_attachment(project["id"], binary)
    result = bridge.index_attachment_content(project["id"], "برنامج.bin")
    assert result["indexed"] == 0
    with pytest.raises(ProjectMemoryBridgeError):
        bridge.index_attachment_content(project["id"], "غير-موجود.txt")
    with pytest.raises(ProjectMemoryBridgeError):
        bridge.index_attachment_content(project["id"], "../escape.txt")


# ----------------------------------------------------------------- الروابط
def test_link_indexed_with_provenance_and_recalled(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "مراجع")
    store.add_link(project["id"], "https://example.com/roadmap-2026", label="خارطة الطريق")
    result = bridge.index_link(project["id"], "https://example.com/roadmap-2026", label="خارطة الطريق")
    assert isinstance(result, dict) and result["action"] == "added"
    hits = bridge.project_hits(project["id"], "خارطة الطريق example.com")
    assert hits
    provenance = (hits[0].get("meta") or {}).get("provenance", {})
    assert provenance.get("origin") == ORIGIN_LINK
    assert provenance.get("url") == "https://example.com/roadmap-2026"
    recall = bridge.recall_block(project["id"], "مراجع المشروع وخارطة الطريق", sync=False)
    assert "https://example.com/roadmap-2026" in recall


def test_link_index_is_cached_and_stale_removed_on_sync(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "مراجع مستقرة")
    store.add_link(project["id"], "https://example.com/spec", label="المواصفات")
    first = bridge.index_link(project["id"], "https://example.com/spec", label="المواصفات")
    second = bridge.index_link(project["id"], "https://example.com/spec", label="المواصفات")
    assert first["action"] == "added"
    assert second["action"] == "cached"  # لا إعادة إضافة ولا تغيير معرف
    assert first["item"]["id"] == second["item"]["id"]

    # حذف الرابط من project.json يدويًا (محاكاة حذف مرجع) → المزامنة تنسى معلومته
    meta_path = store.projects_root / project["id"] / "project.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    data["links"] = []
    data["updated_at"] = "2030-01-01T00:00:00+00:00"
    meta_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    stats = bridge.sync_project(project["id"])
    assert stats.get("links_forgotten", 0) >= 1
    assert bridge.project_hits(project["id"], "المواصفات example.com") == []


# --------------------------------------------------------- تعليمات المشروع
def test_project_instructions_indexed_and_updated(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "تعليمات", instructions="اللغة الرسمية للعملاء هي العربية الفصحى")
    stats = bridge.sync_project(project["id"])
    assert stats.get("meta_indexed", 0) >= 1
    ns = namespace_for(project["id"])
    items = memory.list_items(project=ns, limit=50)
    assert any("العربية الفصحى" in i["text"] for i in items)
    assert all((i.get("meta") or {}).get("provenance", {}).get("origin") == ORIGIN_META
               for i in items if "العربية الفصحى" in i["text"])

    # تعديل التعليمات → المزامنة تستبدل القديم بالجديد داخل نفس المساحة
    store.update_project(project["id"], instructions="اللغة الرسمية الآن الإنجليزية")
    bridge.sync_project(project["id"])
    texts = [i["text"] for i in memory.list_items(project=ns, limit=50)]
    assert any("الإنجليزية" in t for t in texts)
    assert not any("الفصحى" in t for t in texts)


# ------------------------------------------------- المحادثات: ربط ونسيان
def test_unlinked_conversation_memories_forgotten_on_sync(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "نسيان المحادثات")
    store.add_conversation(project["id"], "conv-keep")
    store.add_conversation(project["id"], "conv-drop")
    conversation_exchange(bridge, project["id"], "conv-keep", "معلومة تبقى: الخطة أ")
    conversation_exchange(bridge, project["id"], "conv-drop", "معلومة تمسح: الخطة ب")
    ns = namespace_for(project["id"])
    assert len(memory.list_items(project=ns, limit=50)) == 2

    store.remove_conversation(project["id"], "conv-drop")
    stats = bridge.sync_project(project["id"])
    assert stats.get("conversations_forgotten", 0) >= 1
    texts = [i["text"] for i in memory.list_items(project=ns, limit=50)]
    assert any("الخطة أ" in t for t in texts)
    assert not any("الخطة ب" in t for t in texts)


def test_forget_conversation_direct(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "حذف محادثة")
    store.add_conversation(project["id"], "conv-x")
    conversation_exchange(bridge, project["id"], "conv-x", "سر مؤقت للحذف: رمز 9988")
    assert bridge.forget_conversation(project["id"], "conv-x") >= 1
    assert memory.list_items(project=namespace_for(project["id"]), limit=50) == []


def test_forget_keyword_scoped_to_project_only(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    one = add_project(store, "واحد")
    two = add_project(store, "اتنين")
    store.add_conversation(one["id"], "c1")
    store.add_conversation(two["id"], "c2")
    conversation_exchange(bridge, one["id"], "c1", "المورد المشترك: مؤسسة الأمل")
    conversation_exchange(bridge, two["id"], "c2", "المورد المشترك: مؤسسة الأمل")
    assert bridge.forget_keyword(one["id"], "مؤسسة الأمل") >= 1
    # مشروع «اتنين» لم يُمس:
    assert any("مؤسسة الأمل" in i["text"]
               for i in memory.list_items(project=namespace_for(two["id"]), limit=50))
    # والذاكرة العامة أيضًا لم تُمس:
    memory.add("مؤسسة الأمل ذكرت في ذاكرتي العامة", kind="semantic", project="personal")
    bridge.forget_keyword(one["id"], "مؤسسة الأمل")
    assert any("مؤسسة الأمل" in i["text"] for i in memory.list_items(project="personal", limit=50))


# ------------------------------------------------------------- التعديل
def test_edit_item_preserves_provenance_and_history(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "تعديل")
    store.add_conversation(project["id"], "conv-e")
    bridge.remember_exchange(project["id"], "conv-e", "الموعد النهائي 5 مارس")
    old = memory.list_items(project=namespace_for(project["id"]), limit=5)[0]
    result = bridge.edit_item(project["id"], old["id"], "الموعد النهائي 12 مارس بعد التمديد")
    assert isinstance(result, dict) and result["action"] in {"added", "replaced", "merged"}
    new_id = result["item"]["id"]
    assert new_id != old["id"]
    new_item = memory.get_item(new_id)
    provenance = (new_item.get("meta") or {}).get("provenance", {})
    assert provenance.get("origin") == ORIGIN_CHAT           # المصدر الأصلي محفوظ
    assert provenance.get("conversation_id") == "conv-e"
    assert provenance.get("edited_at")                        # مع تاريخ التعديل
    history = (new_item.get("meta") or {}).get("edit_history", [])
    assert any("5 مارس" in str(h.get("text", "")) for h in history)
    assert memory.get_item(old["id"]) is None                 # القديم حُذف فعليًا
    # تعديل عنصر من مشروع آخر مرفوض:
    other = add_project(store, "آخر")
    assert bridge.edit_item(other["id"], new_id, "محاولة عبور") is None


# --------------------------------------------- حذف المشروع والاستمرارية
def test_project_delete_purges_namespace_and_persisted_orphans(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "يحذف")
    store.add_conversation(project["id"], "c1")
    conversation_exchange(bridge, project["id"], "c1", "بيانات المشروع المحذوف: كود 777")
    ns = namespace_for(project["id"])
    assert memory.list_items(project=ns, limit=50)

    assert store.delete_project(project["id"], confirm=True) is True
    assert bridge.purge_project(project["id"]) >= 1
    assert memory.list_items(project=ns, limit=50) == []

    # ومسح يتيم بعد حذف خارجي بلا purge (مثل انهيار قبل التنظيف):
    orphan = add_project(store, "يتيم")
    store.add_conversation(orphan["id"], "c2")
    conversation_exchange(bridge, orphan["id"], "c2", "نص يتيم")
    import shutil
    shutil.rmtree(store.projects_root / orphan["id"])
    purged = bridge.purge_missing_projects()
    assert orphan["id"] in purged
    assert memory.list_items(project=namespace_for(orphan["id"]), limit=50) == []


def test_sync_all_reports_and_purges_orphans(tmp_path):
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "شامل")
    store.add_conversation(project["id"], "c1")
    conversation_exchange(bridge, project["id"], "c1", "نص المزامنة الشاملة")
    stats = bridge.sync_all()
    assert stats["projects"] >= 1 and stats.get("purged_orphans") == []


def test_persistence_across_app_restart(tmp_path):
    """الاستمرارية على القرص: سياق المشروع يبقى بعد إغلاق التطبيق وفتحه."""
    store, memory, bridge = make_env(tmp_path)
    project = add_project(store, "استمرارية", instructions="نظام التسعير بالدولار فقط")
    store.add_conversation(project["id"], "conv-old-1")
    conversation_exchange(bridge, project["id"], "conv-old-1",
                          "قررنا إطلاق النسخة الأولى في يناير",
                          "تم تسجيل قرار الإطلاق في يناير")

    # «إعادة تشغيل التطبيق»: كائنات جديدة كليًا من نفس أماكن التخزين على القرص.
    store2 = ProjectWorkspaceStore(tmp_path / "veio-data")
    memory2 = SemanticMemory(tmp_path / "memory-root")
    bridge2 = ProjectMemoryBridge(store2, memory2)

    assert store2.get_project(project["id"])["conversation_ids"] == ["conv-old-1"]
    recall = bridge2.recall_block(project["id"], "إمتى إطلاق النسخة الأولى؟")
    assert "يناير" in recall, "سياق المشروع لازم يفضل موجود بعد إعادة التشغيل"
    assert "conv-old-1" in recall
    hits = bridge2.project_hits(project["id"], "نظام التسعير")
    assert any("الدولار" in str(h.get("text", "")) for h in hits)


# ------------------------------------------------------------- الاسترجاع
def test_recall_block_empty_when_nothing_relevant(tmp_path):
    store, _, bridge = make_env(tmp_path)
    project = add_project(store, "فاضي")
    assert bridge.recall_block(project["id"], "أي سؤال", sync=False) == ""


def test_recall_block_bounded_and_labeled(tmp_path):
    store, _, bridge = make_env(tmp_path)
    project = add_project(store, "حدود الاسترجاع")
    store.add_conversation(project["id"], "c1")
    for i in range(10):
        bridge.remember_exchange(project["id"], "c1", f"نقطة محفوظة رقم {i} عن تسويق المنتج")
    recall = bridge.recall_block(project["id"], "تسويق المنتج", project_limit=3, global_limit=0, sync=False)
    assert recall.count("\n- ") <= 3
    assert recall.startswith("[ذاكرة مشروع")
    assert recall.endswith("]")


def test_project_memory_summary_and_stats(tmp_path):
    store, _, bridge = make_env(tmp_path)
    project = add_project(store, "إحصاء")
    store.add_conversation(project["id"], "c1")
    conversation_exchange(bridge, project["id"], "c1", "معلومة للإحصاء عن الميزانية")
    summary = bridge.project_memory_summary(project["id"])
    assert "1 معلومة" in summary
    stats = bridge.project_stats(project["id"])
    assert stats["total"] >= 1
    assert stats["origins"].get(ORIGIN_CHAT, 0) >= 1
    assert stats["namespace"] == f"{NAMESPACE_PREFIX}{project['id']}"


def test_bridge_requires_real_dependencies():
    with pytest.raises(ProjectMemoryBridgeError):
        ProjectMemoryBridge(None, None)
    with pytest.raises(ProjectMemoryBridgeError):
        ProjectMemoryBridge(object(), object())


def test_sync_project_on_missing_project_raises(tmp_path):
    store, _, bridge = make_env(tmp_path)
    with pytest.raises(Exception):
        bridge.sync_project("does-not-exist")
