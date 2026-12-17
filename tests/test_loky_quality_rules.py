# -*- coding: utf-8 -*-
"""اختبارات DSL قواعد الجودة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_quality_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_quality_rules", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def base_rule(**overrides):
    rule = {"rule_id": "r1", "check": "min_length", "params": {"min": 10}}
    rule.update(overrides)
    return rule


def test_normalize_rejects_bad_shape(mod):
    for bad in ["نص", {}, {"rule_id": "x"}, {"rule_id": "x", "check": "unknown_check",
                "params": {}}, {"rule_id": "x", "check": "min_length", "params": {},
                "severity": "fatal"}, {"rule_id": "x", "check": "min_length",
                "params": {"min": 5}, "enabled": "نعم"}]:
        with pytest.raises(mod.RuleError):
            mod.normalize_rule(bad)


def test_check_params_validation(mod):
    with pytest.raises(mod.RuleError):
        mod.normalize_rule(base_rule(params={"min": 0}))
    with pytest.raises(mod.RuleError):
        mod.normalize_rule({"rule_id": "r", "check": "contains_any", "params": {"phrases": []}})
    with pytest.raises(mod.RuleError):
        mod.normalize_rule({"rule_id": "r", "check": "regex_present", "params": {"pattern": "("}})
    with pytest.raises(mod.RuleError):
        mod.normalize_rule({"rule_id": "r", "check": "max_length", "params": {"max": "كثير"}})


def test_min_max_length_rules(mod):
    rule = base_rule(params={"min": 5})
    assert mod.evaluate_rule(rule, "قصير") is None
    note = mod.evaluate_rule(rule, "abc")
    assert note and note["severity"] == "error"
    max_rule = base_rule(rule_id="r2", check="max_length", params={"max": 3})
    assert mod.evaluate_rule(max_rule, "أكثر") is not None


def test_contains_any_and_none(mod):
    any_rule = {"rule_id": "cite", "check": "contains_any",
                "params": {"phrases": ["المصدر", "مرجع"]}, "severity": "warning"}
    assert mod.evaluate_rule(any_rule, "وفق المصدر الرسمي") is None
    assert mod.evaluate_rule(any_rule, "بلا ذكر") is not None
    none_rule = {"rule_id": "safe", "check": "contains_none",
                 "params": {"phrases": ["سر", "كلمة المرور"]}}
    assert mod.evaluate_rule(none_rule, "نص نظيف") is None
    note = mod.evaluate_rule(none_rule, "يحوي كلمة المرور هنا")
    assert "ممنوعة" in note["detail"]


def test_regex_rules(mod):
    present = {"rule_id": "date", "check": "regex_present",
               "params": {"pattern": r"\d{4}-\d{2}-\d{2}"}}
    assert mod.evaluate_rule(present, "بتاريخ 2026-12-17") is None
    assert mod.evaluate_rule(present, "بلا تاريخ") is not None
    absent = {"rule_id": "nourl", "check": "regex_absent", "params": {"pattern": "https?://"},
              "severity": "warning"}
    assert mod.evaluate_rule(absent, "نص داخلي") is None
    assert mod.evaluate_rule(absent, "راجع https://example.com") is not None


def test_sentences_and_fences_and_placeholders(mod):
    sent = {"rule_id": "s", "check": "max_sentences", "params": {"max": 2}}
    assert mod.evaluate_rule(sent, "جملة أولى. جملة ثانية!") is None
    assert mod.evaluate_rule(sent, "واحدة. اثنتان. ثلاثة؟") is not None
    fence = {"rule_id": "f", "check": "code_fenced", "params": {}}
    assert mod.evaluate_rule(fence, "نص عادي بلا كود") is not None
    fenced = "شرح\n\u0060\u0060\u0060python\nprint(1)\n\u0060\u0060\u0060\nنهاية"
    assert mod.evaluate_rule(fence, fenced) is None
    ph = {"rule_id": "p", "check": "no_placeholder", "params": {}}
    assert mod.evaluate_rule(ph, "جاهز تمامًا") is None
    assert mod.evaluate_rule(ph, "TODO لاحقًا") is not None


def test_starts_with_and_disabled(mod):
    start = {"rule_id": "greet", "check": "starts_with_any", "params": {"phrases": ["مرحبًا"]}}
    assert mod.evaluate_rule(start, "مرحبًا بك") is None
    assert mod.evaluate_rule(start, "أهلًا") is not None
    off = base_rule(enabled=False, params={"min": 1000})
    assert mod.evaluate_rule(off, "أي نص") is None


def test_validate_ruleset_reports_duplicates(mod):
    rules = [base_rule(), base_rule(), {"rule_id": "bad", "check": "nope", "params": {}}]
    problems = mod.validate_ruleset(rules)
    assert any("مكرر" in p for p in problems)
    assert any("غير معروف" in p for p in problems)
    assert mod.validate_ruleset([base_rule()]) == []


def test_evaluate_ruleset_batch_with_skips(mod):
    rules = [base_rule(), {"rule_id": "x", "check": "min_length"}]
    answers = [{"answer_id": "a1", "text": "نص قصير جدًا"},
               {"answer_id": "a2", "text": "نص كافٍ الطول بكل تأكيد"},
               {"answer_id": "", "text": "بلا معرف"}]
    report = mod.evaluate_ruleset(rules, answers)
    assert report["rules_active"] == 1 and len(report["rules_skipped"]) == 1
    assert report["answers_processed"] == 2 and report["answers_invalid"] == 1
    assert len(report["findings"]["a1"]) == 1
    assert report["findings"]["a2"] == []


def test_score_weights_and_floor(mod):
    def note(sev, rid):
        return {"severity": sev, "rule_id": rid, "check": "min_length", "detail": ""}
    report = {"findings": {
        "good": [],
        "warned": [note("warning", "w")],
        "broken": [note("error", "e"), note("warning", "w")],
        "doomed": [note("error", "e1"), note("error", "e2"), note("error", "e3"), note("error", "e4")],
    }}
    scores = mod.ruleset_score(report)["scores"]
    assert scores == {"good": 100, "warned": 90, "broken": 65, "doomed": 0}


def test_score_includes_documented_weights(mod):
    result = mod.ruleset_score({"findings": {}})
    assert result["weights"] == {"error": 25, "warning": 10, "info": 0}
    assert result["scale"] == "0..100"
