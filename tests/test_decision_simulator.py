# -*- coding: utf-8 -*-
"""اختبارات مُحاكي القرار (النظام 39): مقارنة سيناريوهات فوق الإدراك (2)."""
from __future__ import annotations

import sys

import pytest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from features.loky_decision_simulator import FEATURE_ID, ScenarioLab, SimulatorError  # noqa: E402


def _make(tmp_path, risk_fn=None):
    return ScenarioLab(tmp_path, risk_fn=risk_fn or (lambda text: ["خطر تجريبي"]))


def test_feature_id_matches_system_39():
    assert FEATURE_ID == "LOKY-039"


def test_create_decision_normalizes_weights(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("شراء لابتوب", {"سعر": 3, "أداء": 6, "خفة": 1})
    assert abs(sum(decision["criteria"].values()) - 1.0) < 1e-6
    assert decision["criteria"]["أداء"] > decision["criteria"]["سعر"]


def test_create_decision_validations(tmp_path):
    lab = _make(tmp_path)
    for title, criteria in (("فارغ", {}), ("وزن صفري", {"سعر": 0}), ("وزن نصي", {"سعر": "كثير"})):
        try:
            lab.create_decision(title, criteria)
            raise AssertionError(f"يجب رفض {title}")
        except SimulatorError:
            pass


def test_add_scenario_validations(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار", {"تكلفة": 1, "فائدة": 1})
    try:
        lab.add_scenario(decision["id"], "سيناريو", scores={"تكلفة": 5, "مجهول": 5})
        raise AssertionError("يجب رفض معيار مجهول")
    except SimulatorError:
        pass
    try:
        lab.add_scenario(decision["id"], "سيناريو", scores={"تكلفة": 5, "فائدة": 11})
        raise AssertionError("يجب رفض درجة خارج النطاق")
    except SimulatorError:
        pass
    try:
        lab.add_scenario(decision["id"], "سيناريو", scores={"تكلفة": 5})
        raise AssertionError("يجب رفض معايير ناقصة")
    except SimulatorError:
        pass


def test_evaluate_ranks_by_weighted_score(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار", {"تكلفة": 2, "فائدة": 8})
    lab.add_scenario(decision["id"], "رخيص وضعيف", scores={"تكلفة": 9, "فائدة": 3})
    lab.add_scenario(decision["id"], "غالي وقوي", scores={"تكلفة": 4, "فائدة": 9})
    result = lab.evaluate(decision["id"])
    # غالي وقوي: 4*0.2 + 9*0.8 = 8.0 مقابل رخيص وضعيف: 9*0.2 + 3*0.8 = 4.2
    assert result["ranking"][0]["name"] == "غالي وقوي"
    assert abs(result["ranking"][0]["weighted_score"] - 8.0) < 1e-6
    assert result["leader"] == "غالي وقوي"


def test_evaluate_attaches_declared_risks(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار", {"فائدة": 1})
    lab.add_scenario(decision["id"], "سيناريو أ", scores={"فائدة": 7})
    result = lab.evaluate(decision["id"])
    assert result["ranking"][0]["risks"] == ["خطر تجريبي"]


def test_evaluate_without_scenarios_is_rejected(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار فارغ", {"فائدة": 1})
    try:
        lab.evaluate(decision["id"])
        raise AssertionError("يجب رفض تقييم بلا سيناريوهات")
    except SimulatorError:
        pass


def test_report_text_declares_method_and_leader(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار", {"فائدة": 1})
    lab.add_scenario(decision["id"], "أ", scores={"فائدة": 6})
    text = lab.report_text(decision["id"])
    assert "المنهج" in text
    assert "الأفضل حاليًا: أ" in text
    assert "القرار النهائي للمالك" in text


def test_unknown_decision_id_raises(tmp_path):
    lab = _make(tmp_path)
    try:
        lab.evaluate("D-nope")
        raise AssertionError("يجب رفض معرّف مجهول")
    except SimulatorError:
        pass


def test_persistence_across_instances(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار محفوظ", {"فائدة": 1})
    lab.add_scenario(decision["id"], "أ", scores={"فائدة": 5})
    reopened = _make(tmp_path)
    assert reopened.list_decisions()[0]["title"] == "قرار محفوظ"
    assert reopened.evaluate(decision["id"])["ranking"][0]["weighted_score"] == 5.0


def test_non_finite_weights_and_scores_are_rejected(tmp_path):
    lab = _make(tmp_path)
    for bad in (float("nan"), float("inf"), float("-inf"), True):
        try:
            lab.create_decision("قرار", {"وزن": bad})
            raise AssertionError("يجب رفض وزن غير محدود")
        except SimulatorError:
            pass
    decision = lab.create_decision("قرار", {"فائدة": 1})
    for bad in (float("nan"), float("inf"), float("-inf"), True):
        try:
            lab.add_scenario(decision["id"], "سيناريو", scores={"فائدة": bad})
            raise AssertionError("يجب رفض درجة غير صالحة")
        except SimulatorError:
            pass


def test_unavailable_risk_assessment_is_not_reported_as_zero_risks(tmp_path):
    lab = ScenarioLab(tmp_path, risk_fn=lambda text: None)
    decision = lab.create_decision("قرار", {"فائدة": 1})
    lab.add_scenario(decision["id"], "سيناريو", scores={"فائدة": 7})
    result = lab.evaluate(decision["id"])
    assert result["ranking"][0]["risks"] == []
    assert result["ranking"][0]["risk_assessment_available"] is False


def test_corrupt_decision_store_fails_closed_without_overwrite(tmp_path):
    path = tmp_path / "decision_simulator.json"
    original = "corrupt decision data"
    path.write_text(original, encoding="utf-8")
    try:
        ScenarioLab(tmp_path)
        raise AssertionError("يجب رفض ملف القرارات التالف")
    except SimulatorError:
        pass
    assert path.read_text(encoding="utf-8") == original


def test_scenario_count_is_bounded_and_long_titles_rejected(tmp_path):
    from features.loky_decision_simulator import _MAX_SCENARIOS_PER_DECISION
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار", {"فائدة": 1})
    for index in range(_MAX_SCENARIOS_PER_DECISION):
        lab.add_scenario(decision["id"], f"سيناريو {index}", scores={"فائدة": index % 11})
    try:
        lab.add_scenario(decision["id"], "الزيادة", scores={"فائدة": 5})
        raise AssertionError("يجب رفض سيناريو يتجاوز الحد")
    except SimulatorError:
        pass
    try:
        lab.create_decision("ع" * 161, {"فائدة": 1})
        raise AssertionError("يجب رفض عنوان طويل")
    except SimulatorError:
        pass


def test_failed_persistence_rolls_back_decision_and_scenario_mutations(tmp_path):
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار قائم", {"فائدة": 1})

    def fail_save():
        raise OSError("simulated disk failure")

    lab._save = fail_save
    try:
        lab.create_decision("قرار لا يحفظ", {"فائدة": 1})
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass
    try:
        lab.add_scenario(decision["id"], "بديل لا يحفظ", scores={"فائدة": 7})
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass

    assert [item["title"] for item in lab.list_decisions()] == ["قرار قائم"]
    assert lab.list_decisions()[0]["scenarios"] == 0



def test_concurrent_scenario_writes_keep_every_scenario(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    lab = _make(tmp_path)
    decision = lab.create_decision("قرار متزامن", {"فائدة": 1})
    names = [f"بديل {index}" for index in range(24)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(
            lambda name: lab.add_scenario(decision["id"], name, scores={"فائدة": 7}),
            names,
        ))
    assert lab.list_decisions()[0]["scenarios"] == len(names)
    ranking = lab.evaluate(decision["id"])["ranking"]
    assert {item["name"] for item in ranking} == set(names)


def test_rejects_symlinked_storage_directory(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "decision-link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")
    with pytest.raises(SimulatorError, match="رابطًا رمزيًا"):
        ScenarioLab(link)



def test_two_decision_simulator_instances_preserve_each_others_writes(tmp_path):
    first = _make(tmp_path)
    second = _make(tmp_path)
    first_decision = first.create_decision("قرار النسخة الأولى", {"فائدة": 1})
    second_decision = second.create_decision("قرار النسخة الثانية", {"فائدة": 1})

    first.add_scenario(first_decision["id"], "بديل أول", scores={"فائدة": 8})
    second.add_scenario(second_decision["id"], "بديل ثان", scores={"فائدة": 6})

    rows = first.list_decisions()
    assert {item["title"] for item in rows} == {
        "قرار النسخة الأولى", "قرار النسخة الثانية"
    }
    assert {item["scenarios"] for item in rows} == {1}
