"""Phase 5 (computer control): session review + safe replay + window close.

Pure-Python tests: the replayer runs against a fake driver, session logs are
synthetic JSONL in tmp_path, and main.py is verified with source guards
(the sandbox cannot load Qt).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "modules" / "core"))

import loky_control_sessions as sessions
import lok_partial_features


def _write_log(path: Path, entries: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n", encoding="utf-8")
    return path


def _sample_entries():
    return [
        {"step": 1, "action": {"action": "click", "x": 500, "y": 300, "target": "زر الفتح", "risk": "low"}},
        {"step": 1, "result": "click at (960,540)"},
        {"step": 2, "action": {"action": "type", "text": "hello", "target": "حقل البحث", "risk": "low"}},
        {"step": 2, "result": "typed 5 chars"},
        {"step": 3, "action": {"action": "open_url", "url": "https://example.com", "target": "موقع", "risk": "low"}},
        {"step": 4, "action": {"action": "shell", "command": "dir", "risk": "low"}},
        {"step": 5, "action": {"action": "open_url", "url": "https://pay.example.com/checkout", "target": "دفع", "risk": "low"}},
        {"step": 6, "action": {"action": "done", "summary": "تم", "evidence": "الصفحة ظهرت", "risk": "low"}},
        {"finished": "تمت المهمة", "steps": 6, "ok": True},
    ]


# ---------------------------------------------------------------- classification

def test_classification_safe_vs_sensitive():
    assert sessions.classify_action({"action": "click", "x": 10, "y": 20}) == "safe"
    assert sessions.classify_action({"action": "scroll", "x": 5, "y": 5, "dy": 3}) == "safe"
    assert sessions.classify_action({"action": "wait", "seconds": 2}) == "safe"
    assert sessions.classify_action({"action": "type", "text": "hello"}) == "sensitive"
    assert sessions.classify_action({"action": "key", "keys": "ctrl+s"}) == "sensitive"
    assert sessions.classify_action({"action": "shell", "command": "dir"}) == "sensitive"
    assert sessions.classify_action({"action": "drag", "x": 1, "y": 2, "to_x": 3, "to_y": 4}) == "sensitive"
    assert sessions.classify_action({"action": "done", "summary": "x"}) == "sensitive"


def test_classification_risk_and_sensitive_words_and_urls():
    assert sessions.classify_action({"action": "click", "x": 1, "y": 2, "risk": "high"}) == "sensitive"
    assert sessions.classify_action({"action": "click", "x": 1, "y": 2, "target": "زر الحذف"}) == "sensitive"
    assert sessions.classify_action({"action": "open_url", "url": "ftp://x.com"}) == "sensitive"
    assert sessions.classify_action({"action": "open_url", "url": "https://example.com"}) == "safe"
    assert sessions.classify_action({"action": "open_app", "name": "المفكرة"}) == "safe"
    assert sessions.classify_action({"action": "open_app", "name": "حذف البرنامج"}) == "sensitive"
    assert sessions.classify_action("not a dict") == "sensitive"


def test_build_replay_plan_counts_and_skips():
    plan = sessions.build_replay_plan(_sample_entries())
    names = [a["action"] for a in plan["actions"]]
    assert names == ["click", "open_url"]
    assert plan["replayable"] == 2
    assert plan["skipped"] == 4
    assert plan["total"] == 6


def test_classify_entry_meta_for_non_action_entries():
    assert sessions.classify_entry({"step": 1, "result": "clicked"}) == "meta"
    assert sessions.classify_entry({"finished": "x", "ok": True}) == "meta"
    assert sessions.classify_entry({"step": 2, "action": {"action": "move", "x": 1, "y": 1}}) == "safe"


# ---------------------------------------------------------------- listing + summary

def test_list_sessions_newest_first_with_counts(tmp_path):
    old = _write_log(tmp_path / "agent_20260101_000000.jsonl", _sample_entries())
    import os
    os.utime(old, (1_000_000, 1_000_000))
    new = _write_log(tmp_path / "agent_20260102_000000.jsonl", [
        {"step": 1, "action": {"action": "click", "x": 1, "y": 1}},
        {"finished": "ok", "steps": 1, "ok": True},
    ])
    rows = sessions.list_sessions(tmp_path)
    assert [r["name"] for r in rows] == [new.name, old.name]
    assert rows[0]["steps"] == 1 and rows[0]["ok"] is True
    assert rows[1]["steps"] == 6 and rows[1]["ok"] is True
    assert sessions.list_sessions(tmp_path / "missing") == []


def test_load_session_skips_corrupt_lines(tmp_path):
    path = tmp_path / "agent_bad.jsonl"
    path.write_text('{"step": 1, "action": {"action": "click", "x": 1, "y": 2}}\n{broken json\n\n', encoding="utf-8")
    entries = sessions.load_session(path)
    assert len(entries) == 1


def test_summarize_session_renders_review(tmp_path):
    path = _write_log(tmp_path / "agent_review.jsonl", _sample_entries())
    text = sessions.summarize_session(path)
    assert path.name in text
    assert "اكتملت" in text
    assert "آمنة قابلة لإعادة التشغيل: 2" in text
    assert "حساسة" in text and "3" in text
    assert "🟢" in text and "🔒" in text


def test_summarize_session_empty(tmp_path):
    path = _write_log(tmp_path / "agent_empty.jsonl", [{"finished": "لا شيء", "steps": 0, "ok": False}])
    assert "مفيهاش خطوات" in sessions.summarize_session(path)


# ---------------------------------------------------------------- replayer

class FakeDriver:
    def __init__(self):
        self.calls = []

    def size(self):
        return (1920, 1080)

    def click(self, x, y, button="left", clicks=1):
        self.calls.append(("click", x, y, button, clicks))

    def move(self, x, y):
        self.calls.append(("move", x, y))

    def scroll(self, x, y, notches):
        self.calls.append(("scroll", x, y, notches))


def test_replayer_executes_safe_plan_with_scaling(tmp_path):
    driver = FakeDriver()
    plan = sessions.build_replay_plan(_sample_entries())
    replayer = sessions.SessionReplayer(
        driver=driver, plan_actions=plan["actions"], step_delay=0,
        log_dir=tmp_path, progress=lambda s: None,
    )
    result = replayer.run()
    assert "2 خطوة آمنة" in result
    # 0-1000 coordinates scale to real pixels with the same 2px inset as the agent
    click = next(c for c in driver.calls if c[0] == "click")
    assert click[1] == round(500 / 1000 * 1919) and click[2] == round(300 / 1000 * 1079)
    replay_logs = list(tmp_path.glob("replay_*.jsonl"))
    assert len(replay_logs) == 1
    logged = [json.loads(line) for line in replay_logs[0].read_text(encoding="utf-8").splitlines()]
    assert any("result" in e for e in logged) and any("action" in e for e in logged)


def test_replayer_refuses_non_safe_actions(tmp_path):
    replayer = sessions.SessionReplayer(driver=FakeDriver(), step_delay=0,
                                        plan_actions=[{"action": "type", "text": "hi"}])
    assert "مفيش خطوات آمنة" in replayer.run()


def test_replayer_respects_stop_flag(tmp_path):
    replayer = sessions.SessionReplayer(
        driver=FakeDriver(), step_delay=0, log_dir=tmp_path,
        plan_actions=sessions.build_replay_plan(_sample_entries())["actions"],
        should_stop=lambda: True,
    )
    result = replayer.run()
    assert "توقفت" in result


def test_replay_preview_lists_apps_and_urls_from_filtered_plan():
    """Preview shows exactly the apps/URLs of the safe plan and never claims
    an action that classification removed."""
    from loky_control_sessions import build_replay_preview, filter_safe_actions
    raw = [
        {"action": "click", "x": 10, "y": 20},
        {"action": "open_app", "name": "notepad"},
        {"action": "open_url", "url": "https://example.com/page"},
        {"action": "type", "text": "sensitive typing removed from the plan"},
    ]
    safe = filter_safe_actions(raw)
    preview = build_replay_preview(safe)
    assert "notepad" in preview
    assert "https://example.com/page" in preview
    assert "open_url \u00d71" in preview and "open_app \u00d71" in preview
    assert "sensitive typing" not in preview and "type" not in preview.split("\n")[0]
    # The preview corresponds to what the replayer would actually execute.
    replayer = sessions.SessionReplayer(FakeDriver(), raw, step_delay=0)
    assert [a["action"] for a in replayer.actions] == ["click", "open_app", "open_url"]
    assert build_replay_preview(replayer.actions) == preview


def test_replay_preview_truncates_long_urls_readably():
    from loky_control_sessions import build_replay_preview, _shorten_url
    secret_url = "https://example.com/page?token=" + "z" * 80
    display = _shorten_url(secret_url)
    assert display == "https://example.com/page", (
        "query values must never appear in replay previews")
    long_url = "https://example.com/" + "x" * 100
    short = _shorten_url(long_url)
    assert short.startswith("https://example.com") and "\u2026" in short
    assert len(short) < len(long_url)
    preview = build_replay_preview([{"action": "open_url", "url": secret_url}])
    assert display in preview and secret_url not in preview


def test_replay_preview_caps_long_lists_with_honest_remainder():
    from loky_control_sessions import build_replay_preview
    apps = [{"action": "open_app", "name": f"app{i}"} for i in range(9)]
    preview = build_replay_preview(apps)
    assert "+3" in preview  # 9 - 6 shown = honest remainder
    assert "app5" in preview and "app6" not in preview
    urls = [{"action": "open_url", "url": f"https://x{i}.com"} for i in range(8)]
    preview_urls = build_replay_preview(urls)
    assert "2" in preview_urls  # remainder line: 8 - 6
    assert "https://x6.com" not in preview_urls


def test_replay_preview_empty_plan_makes_no_claims():
    from loky_control_sessions import build_replay_preview, filter_safe_actions
    preview = build_replay_preview(filter_safe_actions(
        [{"action": "type", "text": "only sensitive step"}]))
    assert "\u062a\u0637\u0628\u064a\u0642\u0627\u062a" not in preview  # no apps claim
    assert "https://" not in preview  # no URL claim


def test_replayer_open_app_uses_launcher_with_central_approval(tmp_path):
    """Replayed open_app launches through the allow-listed launcher when the
    central gate approves it (fail-closed denial without a gate is covered in
    tests/test_post_merge_repair.py::TestSessionReplayerCentralGating)."""
    import luna_gate
    from modules.foundation.permissions import PermissionManager
    from modules.integration import ExecutionGate

    gate = ExecutionGate(PermissionManager())
    gate.permissions.approvals.grant("app_control", "replay app launch", scope="session")
    luna_gate.configure(gate)

    driver = FakeDriver()
    launches = []

    def launcher(name):
        launches.append(name)
        return True, f"تم فتح {name}"

    replayer = sessions.SessionReplayer(
        driver=driver, step_delay=0, launch_app=launcher,
        plan_actions=[{"action": "open_app", "name": "المفكرة", "target": "محرر نصوص"}],
    )
    assert "1 خطوة آمنة" in replayer.run()
    assert launches == ["المفكرة"]


# ---------------------------------------------------------------- window close (source level)

def test_window_action_supports_close_and_graceful_wm_close():
    source = Path(lok_partial_features.__file__).read_text(encoding="utf-8")
    region = source.split("def window_action")[1].split("def readiness_report")[0]
    assert "'close'" in region
    assert "0x0010" in region
    assert "PostMessageW" in region
    assert not re.search(r"DestroyWindow\s*\(", source)


def test_window_close_command_routed_in_command_handler():
    source = Path(lok_partial_features.__file__).read_text(encoding="utf-8")
    assert "اقفل نافذة" in source and "window_action('close'" in source


# ---------------------------------------------------------------- failure diagnosis

def test_last_failed_session_picks_newest_failure(tmp_path):
    ok_log = _write_log(tmp_path / "agent_ok.jsonl", _sample_entries())
    bad_log = _write_log(tmp_path / "agent_bad.jsonl", [
        {"step": 1, "action": {"action": "click", "x": 1, "y": 2}},
        {"finished": "وصلت للحد الأقصى", "steps": 1, "ok": False},
    ])
    import os
    os.utime(ok_log, (1_000_000, 1_000_000))
    assert sessions.last_failed_session(tmp_path)["name"] == bad_log.name
    assert sessions.last_failed_session(tmp_path / "nope") is None


def test_last_failed_session_ignores_success_and_unknown(tmp_path):
    _write_log(tmp_path / "agent_ok.jsonl", [{"finished": "تم", "steps": 1, "ok": True}])
    _write_log(tmp_path / "agent_unknown.jsonl", [{"step": 1, "action": {"action": "click", "x": 1, "y": 1}}])
    assert sessions.last_failed_session(tmp_path) is None


def test_build_failure_context_pairs_actions_with_results(tmp_path):
    path = _write_log(tmp_path / "agent_ctx.jsonl", _sample_entries())
    context = sessions.build_failure_context(path)
    assert "click زر الفتح -> click at" in context
    assert "OUTCOME" in context and "ok=True" in context
    assert "shell" in context


def test_diagnose_failure_log_only_without_screenshot(tmp_path):
    path = _write_log(tmp_path / "agent_bad.jsonl", [
        {"step": 1, "action": {"action": "click", "x": 5, "y": 5, "target": "زر"}},
        {"step": 1, "result": "click at (9,5)"},
        {"finished": "الشاشة لا تتغير", "steps": 1, "ok": False},
    ])
    captured = {}

    def fake_vision(system, text, jpeg):
        captured["system"], captured["text"], captured["jpeg"] = system, text, jpeg
        return "التشخيص: الزر مش موجود."

    result = sessions.diagnose_failure(path, fake_vision, screenshot=None)
    assert result == "التشخيص: الزر مش موجود."
    assert "click" in captured["text"] and "OUTCOME" in captured["text"]
    assert "timeline only" in captured["text"]
    assert captured["jpeg"] == b""


def test_diagnose_failure_uses_screenshot_and_handles_import_error(tmp_path):
    path = _write_log(tmp_path / "agent_bad.jsonl", [{"finished": "فشل", "steps": 1, "ok": False}])

    def fake_shot():
        return b"jpeg-bytes"

    seen = {}
    def fake_vision(system, text, jpeg):
        seen["jpeg"] = jpeg
        return "تم"
    sessions.diagnose_failure(path, fake_vision, screenshot=fake_shot)
    assert seen["jpeg"] == b"jpeg-bytes"

    def missing_stack():
        raise ImportError("mss")

    notes = {}
    def vision_note(system, text, jpeg):
        notes["note"] = text
        return "تم"
    sessions.diagnose_failure(path, vision_note, screenshot=missing_stack)
    assert "No screenshot available" in notes["note"]


# ---------------------------------------------------------------- main.py wiring (source guards)

def test_main_wires_replay_worker_and_commands():
    source = Path(__file__).resolve().parent.parent.joinpath("main.py").read_text(encoding="utf-8")
    workers_src = Path(__file__).resolve().parent.parent.joinpath("modules", "workers", "background.py").read_text(encoding="utf-8")
    assert "from loky_control_sessions import" in source
    assert "class ControlReplayWorker(QThread)" in workers_src
    assert "def _launch_session_replay()" in source
    assert "control_replay_worker = None" in source
    assert "سجل جلسات التحكم" in source
    assert "راجع آخر جلسة تحكم" in source
    assert "أعد تشغيل" in source and "جلسة" in source
    assert "build_control_replay_plan" in source
    assert "ControlSessionReplayer(" in workers_src
    assert "should_stop=lambda: bool(LOK.emergency_stopped or self.isInterruptionRequested())" in workers_src
    assert "اقفل نافذة" in source


def test_main_wires_failure_diagnosis():
    source = Path(__file__).resolve().parent.parent.joinpath("main.py").read_text(encoding="utf-8")
    workers_src = Path(__file__).resolve().parent.parent.joinpath("modules", "workers", "background.py").read_text(encoding="utf-8")
    assert "class ControlDiagnosisWorker(QThread)" in workers_src
    assert "def _launch_failure_diagnosis()" in source
    assert "last_failed_control_session" in source
    assert "diagnose_control_failure" in source
    assert "capture_control_screen" in source
    assert "شخّص آخر فشل تحكم" in source
    assert "privacy_mode') == 'private'" in source
    assert "control_session_diagnosis" in source
