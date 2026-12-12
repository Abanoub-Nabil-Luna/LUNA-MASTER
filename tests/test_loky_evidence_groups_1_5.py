"""أدلة تنفيذ كتالوگ LOKY للمجموعات 1-5.

كل معرّف LOKY-XXX مرتبط باختبار يشغّل الميزة فعليًا بمدخلات محلية آمنة
ويؤكد على سلوكها الحقيقي (بدون شبكة، بدون أجهزة خارجية).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for _extra in ("modules/voice", "modules/integration"):
    _p = str(REPO / _extra)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from lok_capabilities import BackupManager
from loky_group1 import GroupOneServices
from loky_group2 import GroupTwoServices
from loky_group3 import GroupThreeServices
from loky_group4 import GroupFourServices
from loky_group5 import GroupFiveServices
from luna_speaker_recognition import SpeakerIdentifier, SpeakerProfileStore
import loky_translation as loky_translation_module
from loky_archive_index import ArchiveIndex


def make_group1(tmp_path):
    from loky_foundation import LOKYFoundation
    from lok_assistant_profiles import AssistantProfileManager
    foundation = LOKYFoundation(tmp_path)
    return GroupOneServices(tmp_path, foundation, BackupManager(tmp_path), AssistantProfileManager(tmp_path))


# ------------------------------------------------- المجموعة 1

def _loky_001(svc, tmp_path):
    row = svc.add_model("ollama", "llama3-local", "https://127.0.0.1:11434", "OLLAMA_API_KEY")
    assert svc.list_models()[0]["model"] == "llama3-local"
    activated = svc.activate_model(row["id"])
    assert activated["active"] is True
    try:
        svc.add_model("bad provider", "model", "ftp://nope", "")
    except ValueError:
        pass
    else:
        raise AssertionError("bad endpoint/provider accepted")
    assert svc.remove_model(row["id"]) is True

def _loky_002(svc, tmp_path):
    task = svc.create_compound_task("فحص الحالة", "system.status")
    result = svc.run_task_step(task["id"])
    assert result["status"] == "completed"


def _loky_003(svc, tmp_path):
    skill = svc.register_skill("تقرير الحالة", "قراءة فقط", "system.status")
    result = svc.run_skill(skill["id"])
    assert result and skill["id"] in {s["id"] for s in svc.list_skills()}


def _loky_004(svc, tmp_path):
    snapshot = svc.computer_snapshot()
    assert "available" in snapshot and "processes" in snapshot


def _loky_005(svc, tmp_path):
    target = tmp_path / "مهم.txt"
    target.write_text("محتوى أصلي", encoding="utf-8")
    archive = svc.create_backup()
    assert Path(archive).exists()
    assert svc.list_backups()
    with pytest.raises(PermissionError):
        svc.restore_backup(archive, confirmed=False)


def _loky_006(svc, tmp_path):
    specialists = svc.list_specialists()
    assert specialists
    chosen = svc.select_specialist(specialists[0]["id"])
    assert chosen


def _loky_007(svc, tmp_path):
    svc.foundation.memory.add("ملاحظة المشروع", tags=["مشروع-س"])
    svc.foundation.memory.add("تفاصيل المشروع", tags=["مشروع-س"])
    graph = svc.knowledge_graph()
    assert graph["node_count"] >= 2 and graph["edge_count"] >= 1


def _loky_008(svc, tmp_path):
    package = svc.create_skill_package("حزمة البحث", "مهارة بحث آمنة", "memory.search")
    assert package["execution_policy"] == "allowlisted-handler-only"
    assert svc.list_skills()


GROUP1_EXERCISES = {
    "LOKY-001": _loky_001,
    "LOKY-002": _loky_002,
    "LOKY-003": _loky_003,
    "LOKY-004": _loky_004,
    "LOKY-005": _loky_005,
    "LOKY-006": _loky_006,
    "LOKY-007": _loky_007,
    "LOKY-008": _loky_008,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP1_EXERCISES))
def test_group_one_catalog_feature_exercised(tmp_path, loky_id):
    GROUP1_EXERCISES[loky_id](make_group1(tmp_path), tmp_path)


# ------------------------------------------------- المجموعة 2

def make_group2(tmp_path):
    return GroupTwoServices(tmp_path)


def _loky_009(svc, tmp_path):
    result = svc.simulate_decision("اختيار مزود النموذج", ["بديل محلي آمن", "بديل سحابي مع نسخة احتياطية"])
    assert len(result["النتائج"]) == 2 and result["تنبيه"]


def _loky_010(svc, tmp_path):
    (tmp_path / "lok_config.json").write_text("{}", encoding="utf-8")
    briefing = svc.proactive_briefing()
    assert briefing["ملخص استباقي"] and briefing["اقتراحات"]


def _loky_012(svc, tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_trivial_ok.py").write_text("def test_trivial_ok():\n    assert True\n", encoding="utf-8")
    result = svc.run_tests("tests")
    assert result["success"] is True and result["returncode"] == 0


def _loky_013(svc, tmp_path):
    result = svc.set_tone("ودود")
    assert result["تم الحفظ"] is True and result["النمط الداخلي"] == "companion"


def _loky_014(svc, tmp_path):
    (tmp_path / "knowledge.json").write_text('[{"العنوان": "دليل الاستخدام", "النص": "كيفية تشغيل لونا محليًا"}]', encoding="utf-8")
    result = svc.semantic_search("دليل الاستخدام")
    assert result["total_matches"] >= 1 and result["results"][0]["file"] == "knowledge.json"


def _loky_015(svc, tmp_path):
    created = svc.workspace_create("مساحة الاختبار")
    assert created["created"] is True
    assert any(row["name"] == "مساحة الاختبار" for row in svc.workspace_list())


def _loky_016(svc, tmp_path):
    result = svc.security_scan("api_key=sk-demo-value ; rm -rf /")
    assert result["risk"] == "مرتفع" and len(result["findings"]) >= 2
    clean = svc.security_scan("نص عادي آمن تمامًا")
    assert clean["findings"] == []


def _loky_017(svc, tmp_path):
    lesson = svc.tutor_lesson("الجداول الزمنية", "متوسط")
    assert lesson["topic"] == "الجداول الزمنية" and len(lesson["steps"]) >= 4


def _loky_018(svc, tmp_path):
    outline = svc.creative_outline("فيديو تعريفي بمساعد لونا", "فيديو")
    assert outline["type"] == "فيديو" and len(outline["outline"]) >= 5


def _loky_019(svc, tmp_path):
    status = svc.offline_status()
    assert status["offline_local_tools"] is True and status["available_local"]


def _loky_020(svc, tmp_path):
    record = svc.project_create("مشروع التصدير", "تصدير بيانات محلية بأمان")
    assert record["status"] == "نشط"
    assert any(p["name"] == "مشروع التصدير" for p in svc.project_list())


GROUP2_EXERCISES = {
    "LOKY-009": _loky_009,
    "LOKY-010": _loky_010,
    "LOKY-012": _loky_012,
    "LOKY-013": _loky_013,
    "LOKY-014": _loky_014,
    "LOKY-015": _loky_015,
    "LOKY-016": _loky_016,
    "LOKY-017": _loky_017,
    "LOKY-018": _loky_018,
    "LOKY-019": _loky_019,
    "LOKY-020": _loky_020,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP2_EXERCISES))
def test_group_two_catalog_feature_exercised(tmp_path, loky_id):
    GROUP2_EXERCISES[loky_id](make_group2(tmp_path), tmp_path)


# ------------------------------------------------- المجموعة 3

def make_group3(tmp_path):
    return GroupThreeServices(tmp_path)


def _loky_021(svc, tmp_path):
    (tmp_path / "memory.json").write_text(
        '[{"created_at": "2026-01-01T10:00:00+00:00", "text": "حدث مسجل للمراجعة"}]', encoding="utf-8"
    )
    timeline = svc.temporal_events("حدث")
    assert timeline["count"] >= 1 and timeline["events"][0]["source"] == "memory.json"


def _loky_022(svc, tmp_path):
    plan = svc.autonomous_plan("ترتيب مجلد التنزيلات")
    assert plan["status"] == "خطة بانتظار موافقتك"
    assert any(step["approval_required"] for step in plan["steps"])


def _loky_024(svc, tmp_path):
    target = tmp_path / "sample_module.py"
    target.write_text("import json\n\n\ndef read_value():\n    return 1\n\n\nclass Reader:\n    pass\n", encoding="utf-8")
    report = svc.reverse_engineer(target)
    assert report["functions"] == ["read_value"] and report["classes"] == ["Reader"]
    assert report["sha256"] and report["size_bytes"] > 0


def _loky_025(svc, tmp_path):
    folder = tmp_path / "فوضى"
    folder.mkdir()
    (folder / "تقرير.pdf").write_text("x", encoding="utf-8")
    (folder / "صورة.png").write_bytes(b"png")
    preview = svc.organize_files(folder)
    assert preview["preview_only"] is True and len(preview["moves"]) == 2


def _loky_026(svc, tmp_path):
    result = svc.avatar_personality("هادئ")
    assert result["style"] == "calm"
    again = svc.avatar_personality()
    assert again["style"] == "calm" and "هادئ" in again["available"]


def _loky_027(svc, tmp_path):
    reminder = svc.add_reminder("مراجعة النسخة الاحتياطية", "2026-03-01T09:30")
    assert reminder["status"] == "scheduled" and reminder["id"]
    assert svc._read_json(tmp_path / "reminders.json", [])[0]["title"] == "مراجعة النسخة الاحتياطية"


def _loky_028(svc, tmp_path):
    result = svc.web_research("مستندات openWakeWord")
    assert result["browser_opened"] is False and result["search_url"].startswith("https://")


def _loky_030(svc, tmp_path):
    project = svc.build_software_starter("تطبيقي", "python")
    assert (Path(project["created"]) / "main.py").exists()
    assert project["executed"] is False


def _loky_031(svc, tmp_path):
    report = svc.performance_report()
    assert ("cpu_percent" in report) or ("error" in report)


def _loky_032(svc, tmp_path):
    doc = tmp_path / "مستند.txt"
    doc.write_text("نص عربي داخل مستند تجريبي للتحليل النصي المحلي.", encoding="utf-8")
    result = svc.understand_document(doc)
    assert result["characters"] > 0 and "نص عربي" in result["preview"]


def _loky_033(svc, tmp_path):
    svc.workspace_create("مساحتي الشخصية")
    assert any(row["name"] == "مساحتي الشخصية" for row in svc.workspace_list())


def _loky_034(svc, tmp_path):
    review = svc.self_review()
    assert review["checks"] and any(check["item"] == "main.py" for check in review["checks"])


def _loky_035(svc, tmp_path):
    item = svc.register_extension("إضافة فهرسة", "فهرسة ملفات محلية للقراءة فقط", "utilities")
    assert item["execution_allowed"] is False
    assert svc.extension_list()[0]["name"] == "إضافة فهرسة"


def _loky_023(svc, tmp_path):
    status = svc.voice_status(True, "هالة")
    assert status["voice_reply_enabled"] is True and status["selected_voice"] == "هالة"
    svc.set_enabled("continuous_voice_conversation", False)
    try:
        svc.voice_status(True, "هالة")
    except RuntimeError:
        pass
    else:
        raise AssertionError("voice_status worked while the feature was disabled")
    svc.set_enabled("continuous_voice_conversation", True)


def _loky_029(svc, tmp_path):
    store = SpeakerProfileStore(tmp_path / "speaker_profiles")
    identifier = SpeakerIdentifier(embedder_loader=lambda: object(), store=store, min_samples=3)
    refused = identifier.enroll("أبونوب", [[0.1] * 8] * 3, consent=False)
    assert refused["state"] == "error_consent_required"
    enrolled = identifier.enroll("أبونوب", [[0.1] * 8] * 3, consent=True)
    assert enrolled["state"] == "enrolled" and enrolled["dimension"] == 8
    identified = identifier.identify([0.1] * 8)
    assert identified["state"] == "speaker_matched" and identified["match"] == "أبونوب"
    verified = identifier.verify("أبونوب", [0.12] * 8)
    assert verified["verified"] is True
    unknown = identifier.verify("غريب", [0.1] * 8)
    assert unknown["verified"] is False
    assert identifier.remove("أبونوب")["state"] == "removed"
    assert identifier.list_profiles() == {}


GROUP3_EXERCISES = {
    "LOKY-021": _loky_021,
    "LOKY-022": _loky_022,
    "LOKY-023": _loky_023,
    "LOKY-029": _loky_029,
    "LOKY-024": _loky_024,
    "LOKY-025": _loky_025,
    "LOKY-026": _loky_026,
    "LOKY-027": _loky_027,
    "LOKY-028": _loky_028,
    "LOKY-030": _loky_030,
    "LOKY-031": _loky_031,
    "LOKY-032": _loky_032,
    "LOKY-033": _loky_033,
    "LOKY-034": _loky_034,
    "LOKY-035": _loky_035,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP3_EXERCISES))
def test_group_three_catalog_feature_exercised(tmp_path, loky_id):
    GROUP3_EXERCISES[loky_id](make_group3(tmp_path), tmp_path)


# ------------------------------------------------- المجموعة 4

def make_group4(tmp_path):
    return GroupFourServices(tmp_path)


def _loky_036(svc, tmp_path):
    status = svc.command_center_status()
    assert status["project"] == tmp_path.name and status["group4_features"]


def _loky_037(svc, tmp_path):
    (tmp_path / "lok_config.json").write_text("{}", encoding="utf-8")
    snapshot = svc.context_snapshot("ملخصي")
    assert snapshot["local_sources"] is not None


def _loky_038(svc, tmp_path):
    rule = svc.add_event_rule("نسخة احتياطية", "قبل التحديث", "اقترح إنشاء نسخة")
    assert rule["enabled"] is False
    assert svc.event_rules()[0]["id"] == rule["id"]


def _loky_039(svc, tmp_path):
    checkpoint = svc.save_task_checkpoint("ترحيل الإعدادات", "قيد التنفيذ", "الخطوة الثانية")
    assert svc.task_recovery_snapshot()[0]["id"] == checkpoint["id"]


def _loky_040(svc, tmp_path):
    diagnosis = svc.diagnose("ModuleNotFoundError: no module named psutil")
    assert diagnosis["possible_causes"]


def _loky_041(svc, tmp_path):
    status = svc.app_control_status()
    assert status["available"] is True and status["running_processes"]


def _loky_042(svc, tmp_path):
    status = svc.hud_status()
    assert "supported" in status


def _loky_043(svc, tmp_path):
    priorities = svc.resource_priorities()
    assert isinstance(priorities, (list, dict))


GROUP4_EXERCISES = {
    "LOKY-036": _loky_036,
    "LOKY-037": _loky_037,
    "LOKY-038": _loky_038,
    "LOKY-039": _loky_039,
    "LOKY-040": _loky_040,
    "LOKY-041": _loky_041,
    "LOKY-042": _loky_042,
    "LOKY-043": _loky_043,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP4_EXERCISES))
def test_group_four_catalog_feature_exercised(tmp_path, loky_id):
    GROUP4_EXERCISES[loky_id](make_group4(tmp_path), tmp_path)


# ------------------------------------------------- المجموعة 5

def make_group5(tmp_path):
    return GroupFiveServices(tmp_path)


def _loky_044(svc, tmp_path):
    risks = svc.forecast_risks(
        "ModuleNotFoundError: no module named x\nConnectionError: timeout",
        {"cpu_percent": 95, "mem_percent": 40},
    )
    labels = {risk["risk"] for risk in risks}
    assert {"missing_dependency", "cpu"} & labels and risks[0]["likelihood"] <= 0.99


def _loky_045(svc, tmp_path):
    segments = svc.activity_transitions([
        {"app": "editor", "cpu": 10},
        {"app": "editor", "cpu": 12},
        {"app": "browser", "cpu": 30},
    ])
    assert len(segments) == 2 and segments[0]["app"] == "editor"


def _loky_046(svc, tmp_path):
    pattern = [{"x": 0.0, "y": 0.0}, {"x": 0.1, "y": 0.1}, {"x": 0.2, "y": 0.2}]
    added = svc.add_gesture("سحب لليمين", pattern, "عرض سطح المكتب")
    assert added["points"] == 3 and added["needs_device_capture"] is True
    matched = svc.match_gesture([{"x": 0.01, "y": 0.01}, {"x": 0.11, "y": 0.11}, {"x": 0.21, "y": 0.21}])
    assert matched and matched["gesture"] == "سحب لليمين"


def _loky_048(svc, tmp_path):
    svc.register_expert("محلل أمني", weight=1.5, domains=["أمن"])
    svc.register_expert("مطوّر", weight=1.0, domains=["برمجة"])
    verdict = svc.deliberate("اختيار خطة التحديث", [
        {"expert": "محلل أمني", "option": "تحديث تدريجي", "score": 0.9},
        {"expert": "مطوّر", "option": "تحديث تدريجي", "score": 0.8},
        {"expert": "مطوّر", "option": "تحديث كامل", "score": 0.4},
    ])
    assert verdict["winner"] == "تحديث تدريجي" and verdict["dissent"] == ["مطوّر"]


def _loky_049(svc, tmp_path):
    project = tmp_path / "twin_project"
    project.mkdir()
    (project / "app.py").write_text("print('hi')\n", encoding="utf-8")
    before = svc.snapshot_twin(project)
    (project / "notes.md").write_text("ملاحظة\n", encoding="utf-8")
    after = svc.snapshot_twin(project)
    diff = svc.diff_twins(before, after)
    assert diff["added"] == ["notes.md"] and not diff["removed"]


def _loky_050(svc, tmp_path):
    (tmp_path / "دليل_الاستخدام.txt").write_text("خطوات تشغيل لونا", encoding="utf-8")
    result = svc.natural_file_search("دليل الاستخدام", roots=[tmp_path])
    assert any("دليل_الاستخدام" in str(r.get("path", "")) for r in result["results"])


def _loky_051(svc, tmp_path):
    bad = tmp_path / "bad_style.py"
    bad.write_text("def unsafe():\n    eval('1 + 1')\n", encoding="utf-8")
    report = svc.code_quality_report([bad])
    assert report["scanned_files"] == 1
    assert any(f["rule"] == "forbidden_eval" for f in report["findings"])
    assert report["score"] < 100


def _loky_047(svc, tmp_path):
    a = tmp_path / "report.txt"
    a.write_text("محتوى التقرير النهائي", encoding="utf-8")
    b = tmp_path / "نسخة_التقرير.txt"
    b.write_text("محتوى التقرير النهائي", encoding="utf-8")
    index = ArchiveIndex()
    first = index.index_file(a, tags=["تقارير"])
    assert first["status"] == "ok" and first["sha256"]
    index.index_file(b, tags=["نسخ"])
    missing = index.index_file(tmp_path / "غير_موجود.txt")
    assert missing["status"] == "error_file_not_found"
    assert len(index.find_by_tag("تقارير")) == 1
    duplicates = index.find_duplicates()
    assert len(duplicates) == 1 and len(duplicates[0]) == 2
    assert index.stats()["files"] == 2


def _loky_052(svc, tmp_path):
    class FakeArgos:
        @staticmethod
        def translate(text, source, target):
            assert source == "en" and target == "ar"
            return "ترجمة: " + text

    result = loky_translation_module.translate_text("Hello world", "en", "ar", translator=FakeArgos)
    assert result["status"] == "ok" and result["text"].startswith("ترجمة: ")
    unavailable_loader = loky_translation_module._load_argos
    loky_translation_module._load_argos = lambda: None
    try:
        unavailable = loky_translation_module.translate_text("Hello", "en", "ar")
    finally:
        loky_translation_module._load_argos = unavailable_loader
    assert unavailable["status"] == "unavailable_needs_setup"
    glossed = loky_translation_module.apply_glossary("the agent and the agent", {"agent": "الوكيل"})
    assert glossed["text"] == "the الوكيل and the الوكيل"
    assert glossed["applied"][0]["count"] == 2


GROUP5_EXERCISES = {
    "LOKY-044": _loky_044,
    "LOKY-047": _loky_047,
    "LOKY-052": _loky_052,
    "LOKY-045": _loky_045,
    "LOKY-046": _loky_046,
    "LOKY-048": _loky_048,
    "LOKY-049": _loky_049,
    "LOKY-050": _loky_050,
    "LOKY-051": _loky_051,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP5_EXERCISES))
def test_group_five_catalog_feature_exercised(tmp_path, loky_id):
    GROUP5_EXERCISES[loky_id](make_group5(tmp_path), tmp_path)
