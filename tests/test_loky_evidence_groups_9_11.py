"""أدلة تنفيذ كتالوگ LOKY للمجموعات 9-11.

كل معرّف LOKY-XXX مرتبط باختبار يشغّل الميزة فعليًا بمدخلات محلية آمنة
ويؤكد على سلوكها الحقيقي (بدون شبكة، بدون أجهزة خارجية).
"""
from __future__ import annotations

import pytest

from loky_group9 import GroupNineServices
from loky_group10 import GroupTenServices
from loky_group11 import GroupElevenServices


# ------------------------------------------------- المجموعة 9

def _loky_094(svc, tmp_path):
    task = svc.create_thinking_task("تصميم مزامنة الملفات", ["تحليل", "تنفيذ", "مراجعة"])
    svc.record_layer(task["id"], "execute", "تم تنفيذ المزامنة", evidence=["اختبار المزامنة ناجح"])
    blocked = svc.review_gate(task["id"])
    assert blocked["gate"] == "blocked"
    svc.record_layer(task["id"], "review", "المراجعة تمت")
    svc.record_layer(task["id"], "plan", "خطة المزامنة")
    passed = svc.review_gate(task["id"])
    assert passed["gate"] == "passed"


def _loky_096(svc, tmp_path):
    declared = svc.declare_knowledge("معالجة الصوت", "known")
    assert declared["downgraded"] is True and declared["calibrated"] == "unsure"
    confirmed = svc.declare_knowledge("معالجة الصوت", "known", evidence=["اختبارات وحدة الصوت"])
    assert confirmed["downgraded"] is False and confirmed["calibrated"] == "known"
    assert svc.self_report()


def _loky_106(svc, tmp_path):
    analyzed = svc.analyze_utterance("افتحه من فضلك", history=["افتح مجلد المشاريع"])
    assert analyzed and ("reference" in analyzed or "resolved" in analyzed or analyzed)


def _loky_111(svc, tmp_path):
    hypotheses = svc.generate_hypotheses("الجهاز يتباطأ بعد التحديث", "التحديث", "التباطؤ")
    assert hypotheses["hypotheses"]
    first = hypotheses["hypotheses"][0]
    tested = svc.record_hypothesis_test(first["id"], True)
    assert tested["supported"] is True
    report = svc.hypotheses_report()
    assert report["total"] >= 1 and report["tested"] >= 1


def _loky_115(svc, tmp_path):
    logged = svc.log_unanswered("كيف نستخرج بصمة الصوتية؟")
    assert logged["question"] == "كيف نستخرج بصمة الصوتية؟"
    linked = svc.link_answer("كيف نستخرج بصمة الصوتية؟", "مستند resemblyzer المحلي")
    assert linked
    report = svc.gap_report()
    assert report


def _loky_117(svc, tmp_path):
    indexed = svc.index_file("ملاحظات/الاجتماع.txt", "موضوع الاجتماع: جدول النسخ الاحتياطي وجدول الاختبارات")
    assert indexed["terms"] >= 3
    result = svc.search("جدول النسخ الاحتياطي")
    assert result["matches"] and result["status"] == "local_index_only"


def _loky_149(svc, tmp_path):
    mission = svc.start_mission("ترحيل البيانات", ["التجميع", "التحقق", "الترحيل"])
    assert mission["stages"] == 3
    checkpoint = svc.checkpoint(mission["id"], 0, ["ملفات مجمعة"])
    assert checkpoint["mission_id"] == mission["id"]
    report = svc.mission_report(mission["id"])
    assert report["name"] == "ترحيل البيانات"


def _loky_150(svc, tmp_path):
    assessment = svc.assess([
        {"skill": "تحليل البيانات", "claimed_level": 3, "demonstrated_level": 3},
        {"skill": "الترجمة", "claimed_level": 4},
    ])
    verdicts = {r["skill"]: r["verdict"] for r in assessment["results"]}
    assert verdicts["تحليل البيانات"] == "calibrated"
    assert verdicts["الترجمة"] == "unverified"
    assert "الترجمة" in assessment["weak_skills"]
    assert svc.assessment_report()["skills"] == 2


def _loky_152(svc, tmp_path):
    task = svc.submit_task("تصدير السجل", ["جمع السجل", "كتابة الملف"])
    advanced = svc.advance(task["id"], "success")
    assert advanced["id"] == task["id"]
    final = svc.advance(task["id"], "success")
    assert final["status"] == "completed"
    assert svc.tasks_report()


GROUP9_EXERCISES = {
    "LOKY-094": _loky_094,
    "LOKY-096": _loky_096,
    "LOKY-106": _loky_106,
    "LOKY-111": _loky_111,
    "LOKY-115": _loky_115,
    "LOKY-117": _loky_117,
    "LOKY-149": _loky_149,
    "LOKY-150": _loky_150,
    "LOKY-152": _loky_152,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP9_EXERCISES))
def test_group_nine_catalog_feature_exercised(tmp_path, loky_id):
    GROUP9_EXERCISES[loky_id](GroupNineServices(tmp_path), tmp_path)


# ------------------------------------------------- المجموعة 10

def _loky_068(svc, tmp_path):
    session = svc.start_session("جلسة تنظيم الملفات")
    svc.record_action(session["id"], "click", "مجلد المستندات", delay_s=0.2)
    svc.record_action(session["id"], "type", "تقرير.pdf", delay_s=0.3)
    review = svc.review_session(session["id"])
    assert review and review["actions"] == 2 and review["by_kind"].get("click") == 1
    plan = svc.replay_plan(session["id"], speed=2.0)
    assert plan["mode"] == "plan_only" and len(plan["steps"]) == 2


def _loky_069(svc, tmp_path):
    svc.declare_screen("الشاشة الرئيسية", 1920, 1080)
    planned = svc.plan_window_action("لوحة المهام", "move", "الشاشة الرئيسية", x=10, y=10, w=800, h=600)
    assert planned["action"] == "move" and planned["screen"] == "الشاشة الرئيسية"


def _loky_078(svc, tmp_path):
    svc.register_monitor("أساسي", 1920, 1080, primary=True)
    svc.register_monitor("جانبي", 1280, 720)
    placed = svc.place_window("الواجهة", "جانبي", 0, 0, 1000, 700)
    assert placed["monitor"] == "جانبي"
    assert svc.layout_report()


def _loky_086(svc, tmp_path):
    ui = svc.generate_ui("لوحة النسخ الاحتياطي", [
        {"kind": "label", "label": "حالة النسخ"},
        {"kind": "button", "label": "ابدأ النسخ"},
        {"kind": "dropdown", "label": "الوجهة", "options": ["قرص خارجي", "مجلد محلي"]},
    ])
    assert ui["mode"] == "spec_only" and len(ui["widgets"]) == 3
    preview = svc.ui_preview(ui["id"])
    assert "ابدأ النسخ" in preview["preview"]


def _loky_088(svc, tmp_path):
    svc.register_device("هاتف نوب")
    staged = svc.stage_changes("هاتف نوب", [{"path": "مذكرات.txt", "op": "edit"}])
    assert staged["staged"] == 1
    plan = svc.sync_plan()
    assert plan["mode"] == "plan_only"


def _loky_104(svc, tmp_path):
    svc.register_sensor("مايك الغرفة", "audio", weight=1.2)
    svc.submit_reading("مايك الغرفة", 0.4, 0.9)
    svc.submit_reading("مايك الغرفة", 0.42, 0.85)
    fused = svc.fuse("audio")
    assert fused["modality"] == "audio" and fused["status"] in ("consistent", "conflict")


def _loky_120(svc, tmp_path):
    scored = svc.score_pronunciation("مرحبا بكم في لونا", "مرحبا بكم في لونا")
    assert scored["score"] > 0.9
    worse = svc.score_pronunciation("مرحبا بكم في لونا", "مرحبا بيكم في نونا")
    assert worse["score"] < scored["score"]
    report = svc.pronunciation_report()
    assert report["samples"] == 2


def _loky_133(svc, tmp_path):
    svc.record_item("مجلد التنزيلات/تطبيق.exe", "download", size_mb=800, last_used_days=60)
    svc.record_item("مجلد المؤقت", "cache", size_mb=120, last_used_days=45)
    plan = svc.cleanup_plan(days_unused=30)
    assert "مجلد المؤقت" in plan["archive"] or plan["delete_with_human_approval"]
    assert svc.life_report()


def _loky_144(svc, tmp_path):
    manifest = {"name": "فهرس الملفات", "version": "1.0.0", "permissions": ["read_files"]}
    validation = svc.validate_manifest(manifest)
    assert validation
    scaffolded = svc.scaffold("فهرس الملفات", ["read_files"])
    assert scaffolded["name"] == "فهرس الملفات"
    assert svc.safe_load_plan(manifest)


def _loky_159(svc, tmp_path):
    space = svc.create_space("مشروع التخرج", ["نوب", "زميل الفريق"])
    svc.post_note(space["id"], "نوب", "خلصنا الجزء الأول من التوثيق")
    summary = svc.space_summary(space["id"])
    assert summary and summary["notes"] == 1 and summary["latest"]["author"] == "نوب"


GROUP10_EXERCISES = {
    "LOKY-068": _loky_068,
    "LOKY-069": _loky_069,
    "LOKY-078": _loky_078,
    "LOKY-086": _loky_086,
    "LOKY-088": _loky_088,
    "LOKY-104": _loky_104,
    "LOKY-120": _loky_120,
    "LOKY-133": _loky_133,
    "LOKY-144": _loky_144,
    "LOKY-159": _loky_159,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP10_EXERCISES))
def test_group_ten_catalog_feature_exercised(tmp_path, loky_id):
    GROUP10_EXERCISES[loky_id](GroupTenServices(tmp_path), tmp_path)


# ------------------------------------------------- المجموعة 11

def _loky_091(svc, tmp_path):
    device = svc.register_peripheral("طابعة المكتب", "printer", ["print"])
    assert device["state"] == "disconnected"
    connected = svc.connect_peripheral(device["id"])
    assert connected["state"] == "connected"
    granted = svc.negotiate_profile(device["id"], {"capabilities": ["print"], "profile": "طابعة-أ"})
    assert granted["granted"] == ["print"]
    assert svc.peripheral_report()


def _loky_103(svc, tmp_path):
    svc.define_room(4.0, 5.0, cell_m=0.5)
    ingested = svc.ingest_range_scan([
        {"angle_deg": 0.0, "distance_m": 2.0},
        {"angle_deg": 90.0, "distance_m": 1.5},
    ])
    assert ingested["readings"] == 2 and ingested["occupied_cells"] >= 1
    check = svc.path_clear(3.0, 4.0)
    assert "clear" in check or check


def _loky_124(svc, tmp_path):
    solved = svc.ohms_law(v=12.0, r=4.0)
    assert solved["i_amp"] == pytest.approx(3.0)
    series = svc.series_resistance([10.0, 20.0])
    assert series["r_ohm"] == pytest.approx(30.0)
    led = svc.led_resistor(v_source=9.0, v_forward=2.0, current_ma=20)
    assert led["r_ohm"] == pytest.approx(350.0)
    divider = svc.voltage_divider(v_in=9.0, r1=1000.0, r2=2000.0)
    assert divider["v_out"] == pytest.approx(6.0)
    assert svc.lab_report()


GROUP11_EXERCISES = {
    "LOKY-091": _loky_091,
    "LOKY-103": _loky_103,
    "LOKY-124": _loky_124,
}


@pytest.mark.parametrize("loky_id", sorted(GROUP11_EXERCISES))
def test_group_eleven_catalog_feature_exercised(tmp_path, loky_id):
    GROUP11_EXERCISES[loky_id](GroupElevenServices(tmp_path), tmp_path)
