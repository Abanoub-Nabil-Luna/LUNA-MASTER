from __future__ import annotations

import builtins
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from safety.loky_safety_net import read_error_log, sanitize_log_text, write_error


def test_log_sanitizer_does_not_fall_back_to_raw_text(monkeypatch):
    original_import = builtins.__import__

    def blocked_import(name, *args, **kwargs):
        if name == "modules.foundation.secrets":
            raise ImportError("scrubber unavailable")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked_import)
    source = "api_key=sk-1234567890abcdef"
    result = sanitize_log_text(source)
    assert source not in result
    assert "sk-1234567890abcdef" not in result
    assert result == "[REDACTION_UNAVAILABLE]"


def test_error_log_write_and_read_refuse_symlinked_parent(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    linked = tmp_path / "linked-log-dir"
    try:
        linked.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")

    write_error(linked, "main", RuntimeError, RuntimeError("secret"), None)
    assert not (outside / "loky_errors.log").exists()
    assert read_error_log(linked) == "لا توجد أخطاء مسجّلة."


def test_error_log_write_and_read_refuse_symlinked_file(tmp_path):
    outside = tmp_path / "outside.log"
    outside.write_text("do not disclose", encoding="utf-8")
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    linked = log_dir / "loky_errors.log"
    try:
        linked.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")

    write_error(log_dir, "main", RuntimeError, RuntimeError("secret"), None)
    assert outside.read_text(encoding="utf-8") == "do not disclose"
    assert read_error_log(log_dir) == "لا توجد أخطاء مسجّلة."
