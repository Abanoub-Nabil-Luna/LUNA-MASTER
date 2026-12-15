import json
from pathlib import Path

from loky_system_registry import SYSTEMS, get_system, list_systems, summary, status_text

BASE = Path(__file__).resolve().parent.parent
AUDIT = BASE / "data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json"


def _audit_by_id():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    return {s["id"]: s for s in audit["systems"]}


def test_catalog_contains_sixty_unique_systems():
    assert len(SYSTEMS) == 60
    assert len({x["id"] for x in SYSTEMS}) == 60
    assert summary()["total"] == 60


def test_registry_states_match_evidence_based_audit():
    audit = _audit_by_id()
    for item in SYSTEMS:
        expected = audit[item["id"]]
        assert item["implementation_state"] == expected["implementation_state"], item["id"]
        assert item["runtime_connected"] == expected["runtime_connected"], item["id"]
        assert item["verified"] == expected["verified"], item["id"]


def test_no_system_claims_runtime_or_verification_without_evidence():
    """لا ادعاء اتصال/تحقق بلا سند في التدقيق القائم على الأدلة (مصدر الحقيقة)."""
    audit = _audit_by_id()
    for item in SYSTEMS:
        if item["runtime_connected"] or item["verified"]:
            expected = audit[item["id"]]
            assert expected["runtime_connected"] or expected["verified"], item["id"]
    summary_result = summary()
    assert summary_result["runtime_connected"] == sum(
        1 for s in audit.values() if s["runtime_connected"])
    assert summary_result["verified"] == sum(
        1 for s in audit.values() if s["verified"])


def test_summary_counts_match_audit_distribution():
    audit = _audit_by_id()
    spec_only = sum(1 for s in audit.values() if s["implementation_state"] == "specification_only")
    assert summary()["specification_only"] == spec_only


def test_arabic_lookup_and_status_are_available():
    item = get_system("محاكي القرارات")
    assert item and item["id"] == "decision_simulator"
    text = status_text("Decision Simulator")
    assert "تنفيذ جزئي" in text
    assert "لم يُختبر تشغيليًا بالكامل" in text


def test_merged_systems_report_deprecation_truthfully():
    text = status_text("Language Intelligence")
    assert "أُوقفت بقرار موثق مع بديل متوافق" in text
    audit = {s["id"]: s for s in json.loads(AUDIT.read_text(encoding="utf-8"))["systems"]}
    assert audit["language_intelligence"]["implementation_state"] == "deprecated"
    assert "أُدمج" in audit["language_intelligence"]["notes_ar"]
    assert audit["life_os"]["implementation_state"] == "partial"


def test_status_text_reflects_partial_state_truthfully():
    text = status_text("Study Center")
    assert "التنفيذ موجود بالأدلة؛ يلزم اختباره على جهاز Windows حقيقي قبل الاعتماد" in text
    text = status_text("Computer Control")
    assert "يلزم اختباره على جهاز Windows حقيقي" in text


def test_list_systems_filters_by_category():
    rows = list_systems("أساسي")
    assert rows and all(x["category"] == "أساسي" for x in rows)
    assert len(list_systems()) == 60
