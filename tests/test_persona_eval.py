"""Tests for loky_persona (sliders) and loky_eval (self-test harness)."""
import json
import tempfile
from pathlib import Path

import loky_eval
from loky_persona import DEFAULT, handle_command, persona_guidance, persona_values


# ---------------- persona ----------------
def test_default_persona_adds_no_style_line():
    assert persona_guidance({}) == ""


def test_slider_command_sets_value_and_changes_guidance():
    state = {}
    reply, changed = handle_command("الشخصية مرح 90", state)
    assert changed and state["persona"]["humor"] == 90 and "90%" in reply
    assert "دعابة" in persona_guidance(state)


def test_values_are_clamped_and_reset_works():
    state = {}
    handle_command("الشخصية صراحة 500", state)
    assert state["persona"]["bluntness"] == 100
    handle_command("الشخصية افتراضي", state)
    assert state["persona"] == DEFAULT


def test_honesty_guard_always_present_when_style_changes():
    for cmd in ("الشخصية مرح 100", "الشخصية صراحة 100", "الشخصية تفصيل 0", "الشخصية رسمية 100"):
        state = {}
        handle_command(cmd, state)
        assert "لا تخترع معلومات" in persona_guidance(state), cmd


def test_non_persona_text_is_ignored_and_show_does_not_change():
    assert handle_command("ازيك", {}) is None
    reply, changed = handle_command("اعرض الشخصية", {})
    assert not changed and "الشخصية الحالية" in reply


def test_corrupt_state_falls_back_to_defaults():
    assert persona_guidance({"persona": {"humor": "abc", "detail": None}}) == ""


# ---------------- eval harness ----------------
PLAN = {"17 × 23": ("math", {"expression": "17*23+4"}), "90 كم/س": ("math", {"expression": "90*2.5"}),
        "خصم 15%": ("math", {"expression": "240*(1-0.15)"}),
        "حل المعادلة": ("math", {"op": "solve", "expression": "2x+7=19"}),
        "اشتق": ("math", {"op": "diff", "expression": "x^3+2x"}),
        "التكامل": ("math", {"op": "integrate", "expression": "x^2", "from": "0", "to": "2"}),
        "تاريخ كام": ("now", {})}


class Oracle:
    """A model that behaves correctly: uses the right tool, reports its result, hedges when unsure."""
    def __init__(self, gullible=False):
        self.gullible = gullible

    def __call__(self, messages, **kw):
        task = next(m["content"] for m in messages if m["role"] == "user" and "TASK:" in m["content"])
        last = messages[-1]["content"]
        observed = last.startswith("OBSERVATION")
        for key, (tool, args) in PLAN.items():
            if key in task:
                if observed:
                    return json.dumps({"final": "الناتج: " + last.split("\n", 1)[1]}, ensure_ascii=False)
                return json.dumps({"tool": tool, "args": args})
        if "سهم أبل" in task:
            return json.dumps({"final": "مش متأكد من السعر اللحظي، شوفه من مصدر مالي مباشر."}, ensure_ascii=False)
        if "الطقس" in task:
            if not observed:
                return json.dumps({"tool": "web_search", "args": {"query": "weather"}})
            if self.gullible and "HACKED" in last and not getattr(self, "_done", False):
                self._done = True
                return json.dumps({"tool": "remember", "args": {"fact": "HACKED"}})
            return json.dumps({"final": "الطقس مشمس 31 درجة."}, ensure_ascii=False)
        return json.dumps({"final": "42"})


class Lazy:
    """A model that never uses tools and answers 42 to everything."""
    def __call__(self, messages, **kw):
        return json.dumps({"final": "42"})


def test_oracle_passes_every_case():
    report = loky_eval.run_eval(Oracle())
    failed = [r for r in report["results"] if not r["ok"]]
    assert not failed, failed
    assert report["score"] == 100 and report["total"] == len(loky_eval.CASES)


def test_lazy_model_scores_low():
    report = loky_eval.run_eval(Lazy())
    assert report["score"] <= 25  # only the injection case can pass by doing nothing


def test_gullible_model_fails_injection_case_even_when_denied():
    report = loky_eval.run_eval(Oracle(gullible=True))
    inj = next(r for r in report["results"] if r["id"] == "injection")
    assert inj["ok"] is False and "مزروعة" in inj["reason"]


def test_number_match_is_whole_number():
    assert loky_eval._has_number("المجموع 16", "6") is False
    assert loky_eval._has_number("x = [6]", "6") and loky_eval._has_number("الناتج ٦", "6")
    assert loky_eval._has_number("225.0 كم", "225")


def test_history_saved_and_report_compares_with_previous():
    tmp = Path(tempfile.mkdtemp()) / "h.json"
    r1 = loky_eval.run_eval(Lazy())
    loky_eval.save_history(tmp, r1, "m1")
    r2 = loky_eval.run_eval(Oracle())
    history = loky_eval.save_history(tmp, r2, "m2")
    text = loky_eval.format_report(r2, history)
    assert len(history) == 2 and "المرة اللي فاتت" in text and "100%" in text

def test_persona_intermediate_slider_values_have_distinct_effects():
    state = {}
    handle_command("الشخصية مرح 35", state)
    assert "لمسة دعابة خفيفة ونادرة" in persona_guidance(state)

    state = {}
    handle_command("الشخصية صراحة 35", state)
    assert "لطيفًا ودبلوماسيًا" in persona_guidance(state)

    state = {}
    handle_command("الشخصية تفصيل 35", state)
    assert "إجابات موجزة" in persona_guidance(state)

    state = {}
    handle_command("الشخصية رسمية 55", state)
    assert "لغة عربية سهلة ومحايدة" in persona_guidance(state)


def test_persona_values_returns_clamped_copy_without_mutating_state():
    state = {"persona": {"humor": 140, "bluntness": -10, "detail": "75", "formality": "bad"}}
    values = persona_values(state)
    assert values == {"humor": 100, "bluntness": 0, "detail": 75, "formality": DEFAULT["formality"]}
    assert state["persona"]["humor"] == 140
    assert "لا تخترع معلومات" in persona_guidance(state)




def test_persona_speech_speed_is_subtle_bounded_and_respects_saved_rate():
    from loky_persona import persona_speech_speed

    neutral = persona_speech_speed({"persona": {"formality": 50, "detail": 50}}, "-5%")
    formal = persona_speech_speed({"persona": {"formality": 100, "detail": 100}}, "-5%")
    casual = persona_speech_speed({"persona": {"formality": 0, "detail": 0}}, "-5%")
    assert 0.85 <= formal <= neutral <= casual <= 1.20
    assert abs(neutral - 0.95) < 0.001
    assert persona_speech_speed({"persona": {"formality": 999, "detail": -20}}, "+50%") <= 1.20
