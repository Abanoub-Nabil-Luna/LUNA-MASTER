# -*- coding: utf-8 -*-
"""اختبارات سياسة الاحتفاظ D-06/3 — الحذف الأسرع (7 أيام/تسجيلات بعد الجلسة/ذاكرة يدوي)."""
from __future__ import annotations

import json
import os
import time
from datetime import datetime

import pytest

from luna_retention import (
    DEFAULT_LOG_DAYS,
    enforce_log_retention,
    purge_closed_session_recordings,
    startup_sweep,
    trim_jsonl,
)

NOW = time.time()  # مرجع زمني حقيقي — كل التواريخ نسبية إليه
OLD_ISO = datetime.fromtimestamp(NOW - 40 * 86400).strftime("%Y-%m-%d %H:%M:%S")
NEW_ISO = datetime.fromtimestamp(NOW - 3600).strftime("%Y-%m-%d %H:%M:%S")


def _mk(base, rel, content="x", age_days=0.0):
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    old = NOW - age_days * 86400
    os.utime(p, (old, old))
    return p


@pytest.fixture
def base(tmp_path):
    return tmp_path


# ---------- سجلات 7 أيام ----------

def test_old_log_deleted_new_log_kept(base):
    old = _mk(base, "logs/loky_errors.1.log", age_days=8)
    new = _mk(base, "logs/loky_errors.log", age_days=1)
    rep = enforce_log_retention(base, now=NOW)
    assert not old.exists()
    assert new.exists()
    assert "logs\\loky_errors.1.log" in rep["deleted_logs"] or "logs/loky_errors.1.log" in rep["deleted_logs"]


def test_default_is_seven_days(base):
    six = _mk(base, "logs/a.log", age_days=6.5)
    eight = _mk(base, "logs/b.log", age_days=7.5)
    enforce_log_retention(base, now=NOW)
    assert six.exists() and not eight.exists()
    assert DEFAULT_LOG_DAYS == 7


# ---------- قصّ JSONL سطرًا-سطرًا ----------

def test_audit_log_trimmed_by_timestamp(base):
    p = _mk(base, "audit_log.jsonl")
    lines = [
        json.dumps({"ts": OLD_ISO, "action": "old"}),
        json.dumps({"ts": NEW_ISO, "action": "new"}),
        json.dumps({"no_ts_here": True}),
        "not-json-garbage",
    ]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rep = trim_jsonl(p, days=7, now=NOW)
    kept = p.read_text(encoding="utf-8").strip().splitlines()
    assert rep["removed"] == 1
    assert len(kept) == 3
    assert any("new" in k for k in kept)
    assert any("no_ts_here" in k for k in kept)  # بلا طابع زمني يُبقى
    assert any("not-json-garbage" in k for k in kept)  # تالف يُبقى


def test_agent_runs_jsonl_trimmed_not_deleted(base):
    p = _mk(base, "agent_logs/agent_runs.jsonl")
    p.write_text(
        json.dumps({"ts": OLD_ISO, "run": 1}) + "\n" +
        json.dumps({"ts": NEW_ISO, "run": 2}) + "\n",
        encoding="utf-8")
    rep = startup_sweep(base, now=NOW)
    assert p.exists()  # لا يُحذف كاملة — يُقصّ فقط
    content = p.read_text(encoding="utf-8")
    assert "run1" not in content and '"run": 1' not in content
    assert '"run": 2' in content


# ---------- تسجيلات الجلسات: لا تعيش بعد الإغلاق ----------

def test_previous_run_recordings_purged_at_startup(base):
    r1 = _mk(base, "agent_logs/agent_20261204_100000.jsonl", content='{"act": "click"}')
    r2 = _mk(base, "agent_logs/agent_20261204_110000.jsonl", content='{"act": "scroll"}')
    rep = startup_sweep(base, now=NOW)
    assert not r1.exists() and not r2.exists()
    assert len(rep["purged_recordings"]) == 2


def test_non_agent_files_in_agent_logs_untouched(base):
    keep = _mk(base, "agent_logs/other_thing.json", age_days=30)
    startup_sweep(base, now=NOW)
    assert keep.exists()  # فقط agent_*.jsonl هي التسجيلات


# ---------- الذاكرة: لا تُمحى إطلاقًا ----------

def test_memory_and_user_data_never_touched(base):
    mem = _mk(base, "memory.json", age_days=400)
    chat = _mk(base, "chat_history.json", age_days=400)
    profile = _mk(base, "user_profile.json", age_days=400)
    startup_sweep(base, now=NOW)
    assert mem.exists() and chat.exists() and profile.exists()


# ---------- عزل الجذور وأمان المسارات ----------

def test_outside_roots_never_touched(base):
    outside = _mk(base, "generated_media/old.png", age_days=400)
    startup_sweep(base, now=NOW)
    assert outside.exists()


def test_missing_dirs_no_crash(base):
    rep = startup_sweep(base / "empty_base", now=NOW)
    assert rep["policy"].startswith("D-06/3")


# ---------- الربط بالإقلاع ----------

def test_install_excepthook_runs_retention_sweep(base, monkeypatch):
    import loky_safety_net
    rec = _mk(base, "agent_logs/agent_prev.jsonl", content="{}")
    old_log = _mk(base, "logs/loky_errors.1.log", age_days=9)
    loky_safety_net.install_excepthook(base / "logs")
    assert not rec.exists()      # التسجيل المغلق مُحي من الـsweep
    assert not old_log.exists()  # السجل الأقدم من 7 أيام حُذف
    assert callable(sys_excepthook := __import__("sys").excepthook)
