# -*- coding: utf-8 -*-
"""اختبارات خط الأساس الأمني التشغيلي — نظام #30 (quality_assurance).

ملفات مؤقتة عبر tmp_path فقط؛ بلا شبكة وبلا أسرار حقيقية، والسياقات
المُشوَّهة لا تعرض قيمة أي نمط سر. صلاحيات POSIX تُفحص عبر حقن stat_fn
أيضًا حتى تكون الاختبارات قابلة للتكرار على أي منصة.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "modules" / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from modules.core.core_foundation.security_baseline import (  # noqa: E402
    check_memory_file_permissions,
    check_security_gates,
    check_writable_config_secrets,
    main,
    render_report,
    run_security_baseline,
)

FAKE_TOKEN = "sk-" + "A" * 24


def test_writable_config_with_secret_fails_and_redacts(tmp_path):
    target = tmp_path / "memory.json"
    target.write_text('{"note": "' + FAKE_TOKEN + '"}', encoding="utf-8")
    result = check_writable_config_secrets(tmp_path)
    assert result["status"] == "fail"
    assert result["scanned_files"] >= 1
    finding = result["findings"][0]
    assert finding["rule_id"] == "openai_like_key"
    assert FAKE_TOKEN not in finding["context"]
    assert "████" in finding["context"]


def test_readonly_config_is_not_scanned(tmp_path):
    target = tmp_path / "user_profile.json"
    target.write_text('{"token": "' + FAKE_TOKEN + '"}', encoding="utf-8")
    os.chmod(target, 0o444)
    try:
        if os.access(target, os.W_OK):
            pytest.skip("البيئة تتجاهل صلاحيات القراءة فقط (مثل root على POSIX)")
        result = check_writable_config_secrets(tmp_path)
        assert result["scanned_files"] == 0
        assert result["findings"] == []
        assert result["skipped_readonly"] >= 1
    finally:
        os.chmod(target, 0o666)


def test_memory_permissions_report_real_files(tmp_path):
    writable = tmp_path / "memory.json"
    writable.write_text("{}", encoding="utf-8")
    readonly = tmp_path / "extensions_state.json"
    readonly.write_text("{}", encoding="utf-8")
    os.chmod(readonly, 0o444)
    try:
        result = check_memory_file_permissions(tmp_path)
        by_name = {entry["file"]: entry for entry in result["entries"]}
        assert by_name["memory.json"]["group_or_world_writable"] is True
        assert by_name["extensions_state.json"]["group_or_world_writable"] is False
        assert result["status"] == "warn"
    finally:
        os.chmod(readonly, 0o666)


def test_memory_permissions_accepts_injected_stat_fn(tmp_path):
    (tmp_path / "memory.json").write_text("{}", encoding="utf-8")
    strict = check_memory_file_permissions(
        tmp_path, stat_fn=lambda p: SimpleNamespace(st_mode=0o600)
    )
    loose = check_memory_file_permissions(
        tmp_path, stat_fn=lambda p: SimpleNamespace(st_mode=0o666)
    )
    assert strict["entries"][0]["group_or_world_writable"] is False
    assert loose["entries"][0]["group_or_world_writable"] is True
    assert strict["status"] == "pass"
    assert loose["status"] == "warn"


def test_security_gates_available_in_repo_environment():
    result = check_security_gates()
    assert result["gates"]["luna_gate"]["available"] is True
    assert result["gates"]["path_safety"]["available"] is True
    assert result["missing"] == []
    assert result["status"] == "pass"


def test_run_security_baseline_shape_and_privacy(tmp_path):
    (tmp_path / "integrations.json").write_text(
        '{"api_key": "' + FAKE_TOKEN + '"}', encoding="utf-8"
    )
    report = run_security_baseline(tmp_path)
    assert report["status"] == "fail"
    assert report["system"].startswith("quality_assurance")
    assert len(report["checks"]) == 3
    assert "شبكة" in report["privacy"]
    assert "أسرار" in report["privacy"]
    clean_perms = run_security_baseline(
        tmp_path, stat_fn=lambda p: SimpleNamespace(st_mode=0o600)
    )
    # النمط في الملف القابل للكتابة يبقى سبب الفشل مهما كانت الصلاحيات.
    assert clean_perms["status"] == "fail"
    assert clean_perms["checks"][0]["status"] == "fail"
    assert clean_perms["checks"][1]["status"] == "pass"


def test_render_report_is_viewable_arabic(tmp_path):
    report = run_security_baseline(tmp_path)
    text = render_report(report)
    assert "خط الأساس الأمني التشغيلي" in text
    assert "الحالة العامة" in text
    assert "writable_config_secrets" in text
    assert "security_gates" in text


def test_main_json_mode_and_exit_codes(tmp_path, capsys):
    code_ok = main(["--root", str(tmp_path), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["tool"] == "security_baseline_runtime"
    assert code_ok == 0
    (tmp_path / "memory.json").write_text('{"k": "' + FAKE_TOKEN + '"}', encoding="utf-8")
    code_fail = main(["--root", str(tmp_path), "--json"])
    assert code_fail == 1
    capsys.readouterr()
