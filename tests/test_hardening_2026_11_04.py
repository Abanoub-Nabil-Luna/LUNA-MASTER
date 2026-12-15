"""Regression tests for the 2026-11-04 review fixes."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import computer_control as cc
from lok_core import LOKCore
from lok_capabilities import safe_calculate


def _set_apps(monkeypatch, names):
    monkeypatch.setattr(cc, "APPS", {})
    monkeypatch.setattr(cc, "APP_DISPLAY_NAMES", {})
    for n in names:
        cc._register_app(n, "C:/apps/" + n.replace(" ", "_") + ".exe")


def test_short_name_never_resolves_to_a_different_program(monkeypatch):
    _set_apps(monkeypatch, ["WordPad", "Excel"])
    assert cc.find_app("word") is None  # "word" must not launch WordPad


def test_whole_word_match_is_accepted(monkeypatch):
    _set_apps(monkeypatch, ["Microsoft Word", "WordPad"])
    assert cc.find_app("word").endswith("Microsoft_Word.exe")


def test_ambiguous_name_asks_for_clarification(monkeypatch):
    _set_apps(monkeypatch, ["Visual Studio Code", "Visual Studio Installer"])
    assert cc.find_app("visual studio") is None
    ok, message = cc.launch_app("visual studio")
    assert not ok and "حدد الاسم" in message


def test_exact_name_still_wins(monkeypatch):
    _set_apps(monkeypatch, ["Chrome", "Chrome Remote Desktop"])
    assert cc.find_app("chrome").endswith("Chrome.exe")


def test_safe_calculator_division_by_zero_and_long_input():
    for bad in ("1/0", "5 % 0", "(" * 300 + "1" + ")" * 300):
        try:
            safe_calculate(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad[:10]!r} should raise ValueError")
    assert safe_calculate("2+3*4") == 14


def test_audit_redacts_bare_api_keys(tmp_path):
    core = LOKCore(tmp_path)
    core.audit("x", {"note": "my key is gsk_" + "A" * 30 + " ok"})
    text = core.audit_path.read_text(encoding="utf-8")
    assert "gsk_AAAA" not in text and "REDACTED" in text


def test_audit_log_rotates(tmp_path, monkeypatch):
    core = LOKCore(tmp_path)
    monkeypatch.setattr(LOKCore, "AUDIT_MAX_BYTES", 200)
    for i in range(30):
        core.audit("evt", {"i": i, "pad": "x" * 40})
    assert core.audit_path.with_name(core.audit_path.name + ".1").exists()
    assert core.audit_path.stat().st_size < 5000


def test_corrupt_json_is_preserved_not_overwritten(tmp_path):
    """main.load_json is exercised through its source (main.py needs a GUI to import)."""
    source = (Path(__file__).resolve().parents[1] / "modules" / "services" / "json_store.py").read_text(encoding="utf-8")
    assert ".corrupt-" in source and "except FileNotFoundError" in source
    start = source.index("def load_json")
    end = source.index("\ndef save_json", start)
    import threading
    import time as _time
    ns = {"json": json, "Path": Path, "datetime": __import__("datetime").datetime,
          "JSON_SAVE_LOCK": threading.RLock(), "time": _time,
          "_reject_linked_path": lambda p: None}
    exec(source[start:end], ns)
    bad = tmp_path / "memory.json"
    bad.write_text("{broken", encoding="utf-8")
    assert ns["load_json"](bad, {"facts": []}) == {"facts": []}
    assert not bad.exists()
    assert list(tmp_path.glob("memory.json.corrupt-*"))
    assert ns["load_json"](tmp_path / "missing.json", 5) == 5
