"""Phase 5 batch 3 — مكتبة الأتمتة + وضع المراقب الهادئ + HUD."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

sys_path = str(Path(__file__).resolve().parent.parent / "modules" / "core")
if sys_path not in __import__("sys").path:
    __import__("sys").path.insert(0, sys_path)

import lok_automations as automations
from loky_control_sessions import observe_last_session, summarize_observation, build_replay_plan


def _write_session(path: Path, entries: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n", encoding="utf-8")
    return path


def _sample_entries():
    return [
        {"step": 1, "action": {"action": "click", "x": 500, "y": 300, "target": "زر الفتح", "risk": "low"}},
        {"step": 1, "result": "click at (960,540)"},
        {"step": 2, "action": {"action": "open_url", "url": "https://example.com", "target": "موقع", "risk": "low"}},
        {"step": 3, "action": {"action": "type", "text": "hello", "target": "حقل البحث", "risk": "low"}},
        {"step": 4, "action": {"action": "shell", "command": "dir", "risk": "low"}},
        {"finished": "تمت المهمة", "steps": 4, "ok": True},
    ]


# ---------------------------------------------------------------- automations store

def test_normalize_name_keeps_arabic_and_strips_invalid():
    assert automations.normalize_name("  فتح  البريد ") == "فتح البريد"
    assert automations.normalize_name("فتح/البريد:<>|?*") == "فتح البريد"
    cleaned = automations.normalize_name("a/b\\c:d")
    for bad in ("/", "\\", ":", "?", "*", "<", ">", "|"):
        assert bad not in cleaned


def test_normalize_name_rejects_empty_and_traversal():
    for bad in ("", "   ", ".."):
        with pytest.raises(ValueError):
            automations.normalize_name(bad)


def test_save_automation_keeps_only_safe_actions(tmp_path):
    automation = automations.save_automation(tmp_path, "فتح البريد", _sample_entries())
    assert automation["count"] == 2
    assert automation["skipped_sensitive"] == 2
    assert all(act["action"] not in ("type", "shell") for act in automation["actions"])
    assert (tmp_path / "فتح البريد.json").exists()
    assert automation["actions"] == build_replay_plan(_sample_entries())["actions"]


def test_save_automation_rejects_empty_plan_and_duplicates(tmp_path):
    with pytest.raises(ValueError):
        automations.save_automation(tmp_path, "فارغة", [{"finished": "لا شيء", "steps": 0, "ok": False}])
    automations.save_automation(tmp_path, "مكررة", _sample_entries())
    with pytest.raises(FileExistsError):
        automations.save_automation(tmp_path, "مكررة", _sample_entries())


def test_list_automations_newest_first_and_load(tmp_path):
    automations.save_automation(tmp_path, "الأولى", _sample_entries())
    automations.save_automation(tmp_path, "الثانية", _sample_entries())
    os.utime(tmp_path / "الأولى.json", (1, 1))
    listed = automations.list_automations(tmp_path)
    assert [item["name"] for item in listed] == ["الثانية", "الأولى"]
    assert listed[0]["count"] == 2
    loaded = automations.load_automation(tmp_path, "الأولى")
    assert loaded["name"] == "الأولى" and loaded["count"] == 2
    assert automations.load_automation(tmp_path, "غير موجودة") is None


def test_load_and_delete_automation_tolerates_corrupt(tmp_path):
    (tmp_path / "بايظة.json").write_text("{not json", encoding="utf-8")
    assert automations.load_automation(tmp_path, "بايظة") is None
    assert automations.list_automations(tmp_path) == []
    assert automations.delete_automation(tmp_path, "بايظة") is True
    assert automations.delete_automation(tmp_path, "غير موجودة") is False


def test_describe_automation_arabic_summary(tmp_path):
    automation = automations.save_automation(tmp_path, "وصف", _sample_entries())
    text = automations.describe_automation(automation)
    assert "وصف" in text and "2 خطوة آمنة" in text
    assert "2 خطوة حساسة" in text


# ---------------------------------------------------------------- quiet observer

def test_observe_last_session_running_and_completed(tmp_path):
    assert observe_last_session(tmp_path) is None
    _write_session(tmp_path / "agent_20260101_000000.jsonl", [
        {"step": 1, "action": {"action": "click", "x": 5, "y": 5, "target": "زر"}},
        {"step": 1, "result": "click at (9,5)"},
    ])
    running = observe_last_session(tmp_path)
    assert running["running"] is True and running["ok"] is None and running["steps_done"] == 1
    _write_session(tmp_path / "agent_20260102_000000.jsonl", [
        {"step": 1, "action": {"action": "type", "text": "سري", "target": "حقل"}},
        {"step": 1, "result": "typed"},
        {"finished": "فشلت", "steps": 1, "ok": False},
    ])
    done = observe_last_session(tmp_path)
    assert done["running"] is False and done["ok"] is False
    assert done["name"].endswith("agent_20260102_000000.jsonl")


def test_summarize_observation_arabic_and_sensitive_mark(tmp_path):
    assert "مفيش" in summarize_observation(None)
    text = summarize_observation(observe_last_session(tmp_path))
    assert "مفيش جلسات تحكم شغّالة أو مسجّلة لسه." in text
    _write_session(tmp_path / "agent_20260102_000000.jsonl", [
        {"step": 1, "action": {"action": "type", "text": "سري", "target": "حقل"}},
        {"step": 1, "result": "typed"},
        {"finished": "فشلت", "steps": 1, "ok": False},
    ])
    summary = summarize_observation(observe_last_session(tmp_path))
    assert "متوقفة بفشل" in summary and "🔒" in summary


# ---------------------------------------------------------------- main.py wiring (source guards)

def test_main_wires_automations_observer_hud():
    source = Path(__file__).resolve().parent.parent.joinpath("main.py").read_text(encoding="utf-8")
    ui_src = Path(__file__).resolve().parent.parent.joinpath("modules", "ui", "widgets.py").read_text(encoding="utf-8")
    assert "from lok_automations import" in source
    assert "class ControlHud(QDialog)" in ui_src
    assert "Qt.FramelessWindowHint" in ui_src and "Qt.WindowStaysOnTopHint" in ui_src
    for func in ("_launch_automation_save", "_launch_automation_run", "_launch_automation_delete", "_launch_observer_status"):
        assert f"def {func}(" in source
    assert "control_automation_worker = None" in source and "control_hud = None" in source
    for command in ("وضع المراقب الهادئ", "قائمة الأتمتة", "احفظ آخر جلسة كأتمتة", "شغّل أتمتة", "احذف أتمتة"):
        assert command in source
    assert "save_control_automation" in source and "load_control_automation" in source
    assert "observe_control_session" in source and "summarize_control_observation" in source
    assert "automation_run" in source and "automation_save" in source and "automation_delete" in source
    assert "control_session_observe" in source
    assert "شغّل أتمتة|شغل أتمتة|تشغيل أتمتة|احذف أتمتة|حذف أتمتة|امسح أتمتة" in source


def test_main_automation_run_gates_match_replay_gates():
    source = Path(__file__).resolve().parent.parent.joinpath("main.py").read_text(encoding="utf-8")
    run_block = source[source.index("def _launch_automation_run"):source.index("def _launch_automation_delete")]
    assert "emergency_stopped" in run_block
    assert "action_allowed('computer_control')" in run_block
    assert "import pyautogui" in run_block
    assert "_confirm_dialog" in run_block
    assert "LOK.audit('automation_run'" in run_block
    assert "ControlReplayWorker(automation['actions'], control_lock=_CONTROL_LOCK)" in run_block


def test_planner_build_and_preview_from_json_spec():
    import loky_automation_planner as planner_mod
    actions = {'open_app': lambda params: 'opened', 'wait': lambda params: 'waited'}
    p = planner_mod.AutomationPlanner(actions)
    out = p.build_and_preview({
        'plan_id': 'wf-1', 'name': 'فتح ثم انتظار', 'trigger': 'manual',
        'steps': [
            {'step_id': 's1', 'action': 'open_app', 'params': {'name': 'notepad'},
             'next_step': 's2'},
            {'step_id': 's2', 'action': 'wait', 'params': {'seconds': '2'}},
        ]})
    assert out['ok'] is True and out['errors'] == []
    assert [s['step'] for s in out['preview']] == ['s1', 's2']
    assert out['preview'][0]['params'] == {'name': 'notepad'}
    assert p.list_plans() == []  # المعاينة لا تحفظ الخطة — الحفظ قرار صريح


def test_planner_build_rejects_invalid_specs_with_all_errors():
    import loky_automation_planner as planner_mod
    actions = {'open_app': lambda params: 'opened'}
    p = planner_mod.AutomationPlanner(actions)
    bad = p.build_and_preview({'plan_id': '', 'name': '', 'steps': []})
    assert bad['ok'] is False and len(bad['errors']) >= 2

    loop = p.build_and_preview({
        'plan_id': 'wf-loop', 'name': 'حلقة', 'steps': [
            {'step_id': 'a', 'action': 'open_app', 'next_step': 'b'},
            {'step_id': 'b', 'action': 'open_app', 'next_step': 'a'},
        ]})
    assert loop['ok'] is False and any('حلقة' in e for e in loop['errors'])

    unknown = p.build_and_preview({
        'plan_id': 'wf-u', 'name': 'فعل غير مسجل', 'steps': [
            {'step_id': 'a', 'action': 'format_disk'}]})
    assert unknown['ok'] is False and any('غير مسموح' in e for e in unknown['errors'])

    event = p.build_and_preview({
        'plan_id': 'wf-e', 'name': 'حدث بلا اسم', 'trigger': 'event',
        'steps': [{'step_id': 'a', 'action': 'open_app'}]})
    assert event['ok'] is False and any('اسم الحدث' in e for e in event['errors'])

    assert p.build_and_preview('not-a-dict')['ok'] is False
