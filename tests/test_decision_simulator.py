# -*- coding: utf-8 -*-
"""اختبارات مُحاكي القرار (النظام 39): مقارنة سيناريوهات فوق الإدراك (2)."""
from __future__ import annotations

import sys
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
