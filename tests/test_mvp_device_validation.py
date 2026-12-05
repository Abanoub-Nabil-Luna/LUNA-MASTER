# -*- coding: utf-8 -*-
"""تحقق جهازي لعناصر MVP (P4-3) — المرحلة الرابعة.

يُشغّل المسارات الحقيقية للقدرات الموسومة implemented_needs_device_test ضمن طبقة MVP
(من PRIORITY_TIERS_PROPOSED_2026-12-05.json) على جهاز Windows حقيقي:
ملفات حقيقية، عمليات حقيقية، ذاكرة حقيقية — لا Mock إلا لـLLM الخارجي (موثق في كل اختبار).
أي عنصر لا يمكن التحقق منه في هذه البيئة يُسجل SKIPًا بسبب موثق — لا ادعاء نجاح بلا تنفيذ.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from loky_memory_plus import SemanticMemory                      # CAP-long_term_memory
from loky_context import ContextManager, estimate_tokens, total_tokens  # CAP-short_term_memory
from loky_notify import due_events, render                        # CAP-reminders (محرك الإشعارات)
from loky_safety_net import daily_backup                          # CAP-backup_restore
from loky_agents import route, Orchestrator                       # CAP-task/multi_step_planning
from loky_cognition import classify, grounding_issues             # CAP-explainable_actions
from lok_capabilities import LocalKnowledgeBase                   # CAP-local_file_search + local_knowledge_base


# ---------- CAP-long_term_memory: ذاكرة حقيقية على ملف حقيقي ----------

def test_long_term_memory_real_persistence(tmp_path):
    root = tmp_path / "memory_root"
    m1 = SemanticMemory(root)
    m1.add("المستخدم يعمل على مشروع LUNA", kind="semantic", source="user")
    m1.add("المستخدم يفضل الردود المختصرة", kind="preference", source="user")
    m2 = SemanticMemory(root)  # إعادة تحميل حقيقية من القرص
    hits = m2.search("مشروع LUNA", limit=3)
    assert hits and any("LUNA" in h.get("text", "") for h in hits)
    assert any(root.iterdir())


# ---------- CAP-short_term_memory: سياق حقيقي ----------

def test_short_term_memory_context_shrink_real():
    # ملاحظة صادقة: الوحدة تفرض حدًا أدنى 500 توكن (max(500, budget-reserve)) — نستخدم ميزانية واقعية
    cm = ContextManager(budget=3000)
    limit = 3000 - cm.reserve  # نفس معادلة الوحدة
    msgs = [{"role": "system", "content": "أنت مساعد."}]
    for i in range(40):
        msgs.append({"role": "user", "content": f"رسالة رقم {i}: " + "تفاصيل كثيرة ومهمة " * 30})
        msgs.append({"role": "assistant", "content": f"رد رقم {i}: " + "شرح مطول ومفصل " * 30})
    msgs.append({"role": "user", "content": "السؤال الأخير المهم"})
    before = total_tokens(msgs)
    assert before > limit
    shrunk, report = cm.fit(msgs)
    after = total_tokens(shrunk)
    assert after <= limit
    assert shrunk[-1]["content"] == "السؤال الأخير المهم"  # آخر رسالة لا تُفقد
    assert report["before"] == before and report["after"] == after


# ---------- CAP-computer_control + CAP-system_monitor: قراءة حقيقية ----------

def test_system_monitor_real_reads():
    """قراءات psutil حقيقية — نفس مسارات PR #59."""
    try:
        import psutil
    except ImportError:
        pytest.skip("psutil غير مثبت في هذه البيئة")
    p = psutil.Process()
    assert p.cpu_times() is not None
    assert psutil.disk_usage(str(Path.home())).total > 0


def test_computer_control_real_process_enumeration():
    try:
        from loky_pc_remote import WindowsApi
    except ImportError:
        pytest.skip("loky_pc_remote غير متاح")
    api = WindowsApi()
    procs = api.processes(limit=5)
    assert isinstance(procs, list) and len(procs) >= 1  # جهاز حقيقي: عمليات فعلية


# ---------- CAP-file_creation + CAP-file_reading: كتابة/قراءة حقيقية ----------

def test_file_creation_via_gate_and_real_read_back(tmp_path):
    from lok_partial_features import PartialFeatureSuite
    suite = PartialFeatureSuite(tmp_path)
    suite.state.setdefault("permission_gates", {})["file_create"] = True  # إذن المستخدم
    out = suite.create_file("تقرير_التحقق.txt", "محتوى حقيقي للتحقق")
    assert "ممنوع" not in out and "غير صالح" not in out
    written = list((Path(tmp_path) / "generated").rglob("تقرير_التحقق.txt"))
    assert written and "محتوى حقيقي للتحقق" in written[0].read_text(encoding="utf-8")


# ---------- CAP-local_file_search + CAP-local_knowledge_base: فهرسة/بحث حقيقي ----------

def test_local_knowledge_base_index_and_search_real(tmp_path):
    kb_root = tmp_path / "kb"
    kb_root.mkdir(parents=True)
    docs = tmp_path / "docs"
    docs.mkdir(parents=True)
    (docs / "a.md").write_text("سياسة الخصوصية: البيانات المحلية لا تُرسل للسحابة.", encoding="utf-8")
    (docs / "b.md").write_text("دليل التثبيت: شغّل run_luna.bat على Windows.", encoding="utf-8")
    kb = LocalKnowledgeBase(kb_root)
    stats = kb.index_folder(docs)
    assert isinstance(stats, dict)
    hits = kb.search("الخصوصية", limit=5)
    assert hits and any("الخصوصية" in json.dumps(h, ensure_ascii=False) for h in hits)


# ---------- CAP-reminders: محرك الإشعارات الحقيقي ----------

def test_reminders_notification_engine_real():
    """محرك الإشعارات الحقيقي (loky_notify): ترحيب مرة/يوم + ملخص يومي في ميعاده.
    ملاحظة صادقة: جدولة التذكيرات المسماة نفسها في وحدة أخرى — فجوة متبقية موثقة في التقرير."""
    now = datetime(2026, 12, 5, 21, 30)  # بعد ميعاد الملخص الافتراضي (21:00)
    st1 = {}  # settings() تعيد welcome/daily_summary بإذن المستخدم افتراضيًا
    d1 = due_events(st1, now=now, first_open=True)
    assert any(c == "welcome" for c, _t, _b in d1)
    assert any(c == "daily_summary" for c, _t, _b in d1)  # في ميعاده
    d2 = due_events(st1, now=now, first_open=True)
    assert not any(c in ("welcome", "daily_summary") for c, _t, _b in d2)  # مرة واحدة باليوم
    out = render("reminders", "تذكير", "اجتماع الفريق", {})
    assert isinstance(out, tuple) and len(out) == 2


# ---------- CAP-backup_restore: نسخة احتياطية حقيقية على القرص ----------

def test_backup_restore_real_files(tmp_path):
    (tmp_path / "chat_history.json").write_text('{"msgs": ["مرحب"]}', encoding="utf-8")
    (tmp_path / "lok_config.json").write_text('{"theme": "frost"}', encoding="utf-8")
    target = daily_backup(tmp_path, keep_days=3)
    assert target is not None and target.is_dir()
    assert (target / "chat_history.json").read_text(encoding="utf-8") == '{"msgs": ["مرحب"]}'


# ---------- CAP-audit_log: سجل التدقيق الحقيقي للمستودع (قراءة فقط) ----------

def test_audit_log_real_structure():
    p = Path(__file__).resolve().parents[1] / "audit_log.jsonl"
    if not p.exists():
        pytest.skip("لا يوجد audit_log.jsonl في هذه الشجرة — لا ادعاء")
    lines = [l for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
    assert lines
    entry = json.loads(lines[-1])
    assert isinstance(entry, dict) and entry
    blob = json.dumps(entry, ensure_ascii=False)
    for secret in ("sk-", "AIza", "xoxb"):
        assert secret not in blob  # صفر أسرار في السجل


# ---------- CAP-permission_gates: بوابة حقيقية — فشل مغلق ----------

def test_permission_gate_real_fail_closed():
    import luna_gate
    from test_central_gating_phase1 import _configured_gate
    from modules.foundation.permissions import PermissionDenied
    _configured_gate()  # بوابة حقيقية بمدير صلاحيات فعلي
    with pytest.raises(PermissionDenied):
        luna_gate.require("fs_write", "كتابة غير مصرح بها", origin="agent")  # الافتراضي مغلق


# ---------- CAP-task_planning + CAP-multi_step_planning: تخطيط حقيقي (LLM مُبرمج) ----------

def _script_llm(replies):
    """LLM خارجي مُبرمج الرد (callable كما تتوقعه الوكيلة) — اختبار منطق التخطيط لا النموذج."""
    q = list(replies)
    def llm(messages, task=None, **kw):
        return q.pop(0) if q else ""
    return llm


def test_task_planning_route_and_orchestrator_real():
    agents = route("اكتب تقريرًا وراجعه", max_agents=2)
    assert isinstance(agents, list) and 1 <= len(agents) <= 2
    orch = Orchestrator(_script_llm(["الخطوة 1: جمع المعلومات.\nالخطوة 2: كتابة المسودة.",
                                     "مراجعة: المسودة سليمة."]))
    res = orch.run("اكتب تقريرًا وراجعه") if hasattr(orch, "run") else orch.execute("اكتب تقريرًا وراجعه")
    assert res and isinstance(res, (str, dict))


# ---------- CAP-explainable_actions: تفسير وتأسيس حقيقي ----------

def test_explainable_actions_grounding_real():
    cls = classify("افتح المفكرة واكتب ملاحظة")
    assert hasattr(cls, "kind") and hasattr(cls, "complexity")  # Classification حقيقية
    issues = grounding_issues("الجواب النهائي بلا مصدر", "السياق: الأرقام الرسمية 42")
    assert isinstance(issues, list)


# ---------- CAP-file_safety_scan: رفض المسارات الخطرة (نفس مسار PR #59) ----------

def test_file_safety_scan_traversal_refused_real(tmp_path):
    """السلوك الحقيقي: create_file يعقّم الاسم (basename فقط) داخل generated/ — لا استثناء ولا هروب من الجذر."""
    from lok_partial_features import PartialFeatureSuite
    suite = PartialFeatureSuite(tmp_path)
    suite.state.setdefault("permission_gates", {})["file_create"] = True  # إذن المستخدم
    generated = (tmp_path / "generated").resolve()
    for evil in ("..\\..\\evil.txt", "../../evil.txt"):
        out = suite.create_file(evil, "x")  # لا يرفع استثناء — يعقّم الاسم
        assert "تم إنشاء" in out or "موجود بالفعل" in out, out
        assert all(p.parent == generated for p in tmp_path.rglob("evil.txt"))  # صفر كتابة خارج الجذر
    for bad in ("..", "."):
        assert "غير صالح" in suite.create_file(bad, "x")  # أسماء خطرة صريحة تُرفض


# ---------- CAP-usage_analytics: تحليل استخدام — يحتاج تشغيل التطبيق ----------

def test_usage_analytics_real_state():
    """لا توجد بيانات استخدام حقيقية ضمن شجرة الاختبار العزلة — التحقق الفعلي يتطلب تشغيل التطبيق."""
    pytest.skip("يتطلب تشغيل التطبيق الفعلي لتوليد بيانات استخدام — موثق كفجوة تحقق متبقية")


# ---------- CAP-model_evaluation_lab: مختبر التقييم بلا نموذج خارجي ----------

def test_model_evaluation_lab_offline_checkers_real():
    from loky_eval import _norm, _has_number
    assert isinstance(_norm("نص عربي"), str)
    assert _has_number("النتيجة 42 هدفًا", "42") is True
    assert _has_number("لا أرقام هنا", "42") is False
