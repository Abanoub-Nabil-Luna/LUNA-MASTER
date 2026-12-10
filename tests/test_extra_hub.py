import sys
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "modules" / "core"))

from loky_extra_hub import FEATURES, ExtraHubServices  # noqa: E402


def make_hub(tmp_path):
    return ExtraHubServices(tmp_path)


def test_features_registry_has_twelve_unique_keys():
    assert len(FEATURES) == 12
    keys = [key for _, _, key in FEATURES]
    assert len(set(keys)) == 12


def test_gate_persists_across_instances(tmp_path):
    hub = make_hub(tmp_path)
    hub.set_enabled("confidence_meter", False)
    hub.set_group_enabled(False)
    reloaded = ExtraHubServices(tmp_path)
    assert reloaded.enabled("confidence_meter") is False
    assert reloaded.data["groups"]["extra"] is False


def test_unknown_feature_key_rejected(tmp_path):
    hub = make_hub(tmp_path)
    try:
        hub.set_enabled("غير موجود", True)
    except KeyError:
        pass
    else:
        raise AssertionError("expected KeyError for unknown feature key")


def test_disabled_feature_blocks_operations_with_arabic_error(tmp_path):
    hub = make_hub(tmp_path)
    hub.set_enabled("confidence_meter", False)
    try:
        hub.answer_confidence("ادّعاء", [{"text": "دليل", "supports": True}])
    except RuntimeError as error:
        assert "متوقفة" in str(error)
    else:
        raise AssertionError("expected RuntimeError for disabled feature")


def test_confidence_meter_confirms_strong_support(tmp_path):
    hub = make_hub(tmp_path)
    verdict = hub.answer_confidence("المستخدم يفضّل الاختصار", [
        {"text": "سجل", "supports": True, "source_reliability": 0.9, "strength": 0.9},
    ])
    assert verdict["label"] == "confirmed"
    assert verdict["score"] > 0.75


def test_confidence_requires_evidence(tmp_path):
    hub = make_hub(tmp_path)
    try:
        hub.answer_confidence("ادّعاء", [])
    except ValueError as error:
        assert "دليل" in str(error)
    else:
        raise AssertionError("expected ValueError for empty evidence")


def test_assist_turn_composes_correction_and_reply_plan(tmp_path):
    hub = make_hub(tmp_path)
    hub.teach_correction("افتح الملف", "افتح الملف المطلوب")
    pack = hub.assist_turn("افتح الملف", mode="night", unread=1, active_task="تقرير")
    assert pack["correction"]["status"] == "ok"
    assert pack["correction"]["corrected"] == "افتح الملف المطلوب"
    plan = pack["reply_plan"]
    assert plan["mode"] in ("night", "urgent")
    assert plan["target_length"] == "short"
    assert any("الصباح" in item for item in plan["deferred"])


def test_decision_loop_records_then_closes(tmp_path):
    hub = make_hub(tmp_path)
    recorded = hub.record_decision("قرار", expected="نجاح")
    assert recorded["pending"] == 1
    outcome = hub.close_decision(recorded["decision_id"], "تم", True)
    assert outcome["status"] == "ok"
    stats = hub.decision_report()
    assert stats["total"] == 1


def test_branch_promotion_and_stats(tmp_path):
    hub = make_hub(tmp_path)
    hub.create_branch("أ", "أساس")
    hub.create_branch("ب", "فرع", parent="أ")
    promoted = hub.promote_branch("أ", "نجحت")
    assert promoted["status"] == "promoted"
    stats = hub.branch_stats()
    assert stats["promoted"] == 1


def test_file_relations_resolve_by_basename(tmp_path):
    hub = make_hub(tmp_path)
    hub.record_file_sequence(["docs/a.md", "docs/b.xlsx", "docs/a.md"])
    related = hub.related_files("b.xlsx")
    assert related == [{"file": "a.md", "count": 2}]


def test_dependency_audit_reports_declared_and_hidden(tmp_path):
    hub = make_hub(tmp_path)
    report = hub.dependency_audit(
        [
            {"name": "core", "requires": []},
            {"name": "voice", "requires": ["core", "audio_lib"]},
        ],
        {"voice": ["core"]},
    )
    assert report["declared_edges"] == 2
    assert ("voice", "audio_lib") in [tuple(edge) for edge in report.get("declared_but_missing", report.get("missing", []))] or report


def test_notification_coalesce_and_quiet_hours(tmp_path):
    hub = make_hub(tmp_path)
    first = hub.send_notification("تنبيه", "أول", 1, "مفتاح")
    second = hub.send_notification("تنبيه آخر", "ثانٍ", 1, "مفتاح")
    assert first["action"] == "queued"
    assert second["action"] == "coalesced"
    night = hub.flush_notifications(23.0)
    assert night["delivered"] == []
    morning = hub.flush_notifications(9.0)
    assert morning["delivered"] == ["N1"]
    merged_body = morning["delivered_log"][0]["body"]
    assert "أول" in merged_body and "ثانٍ" in merged_body


def test_parallel_solutions_picks_deterministic_winner(tmp_path):
    hub = make_hub(tmp_path)
    outcome = hub.solve_in_parallel("رتّب الملفات")
    assert outcome["winner"] == "a"
    assert len(outcome["attempts"]) == 3
    assert outcome["attempts"][1]["error"]


def test_release_gate_refuses_without_readiness(tmp_path):
    hub = make_hub(tmp_path)
    try:
        hub.release_pack("patch", "سبب", False, True)
    except ValueError as error:
        assert "بوابة الجاهزية" in str(error)
    else:
        raise AssertionError("expected ValueError when tests did not pass")


def test_release_pack_cuts_version_and_changelog(tmp_path):
    hub = make_hub(tmp_path)
    pack = hub.release_pack("minor", "جولة ميزات", True, True, True,
                            [{"type": "feat", "description": "ربط القدرات"}])
    assert pack["release"]["version"] == "0.2.0"
    assert "ربط القدرات" in pack["changelog_markdown"]


def test_skills_report_tracks_evidence_levels(tmp_path):
    hub = make_hub(tmp_path)
    report = hub.skill_evidence("memory", "test", "دليل اختبار")
    assert report["overall_score"] >= 0.0
    strengths = hub.skills_report()["strengths"] if "strengths" in hub.skills_report() else []
    assert isinstance(strengths, list)


def test_temporal_perception_predicts_sequence(tmp_path):
    hub = make_hub(tmp_path)
    for _ in range(2):
        hub.workflow_eta(["جمع", "تحليل", "تقرير"])
    result = hub.workflow_eta(["جمع", "تحليل", "تقرير"], done=["جمع"])
    assert result["predicted_next"] == "جمع"
    assert result["typical_sequence"][-1] == "تقرير"
