# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

import pytest

from modules.foundation import startup_diagnostics


def _write_failure(root: Path, message: str) -> Path:
    error = RuntimeError(message)
    assert startup_diagnostics.write_startup_diagnostic(
        root, type(error), error, error.__traceback__
    )
    return root / "logs" / "startup_diagnostics.log"


def test_startup_diagnostics_use_canonical_secret_scrubbing(tmp_path):
    google_key = "AIza" + "A" * 32
    github_token = "ghp_" + "B" * 24
    path = _write_failure(tmp_path, f"api_key={google_key} token={github_token}")
    written = path.read_text(encoding="utf-8")
    assert google_key not in written
    assert github_token not in written
    assert "[redacted]" in written


def test_startup_diagnostics_fail_closed_when_scrubber_raises(tmp_path, monkeypatch):
    secret = "AIza" + "C" * 32

    def unavailable(*_args, **_kwargs):
        raise RuntimeError("scrubber unavailable")

    monkeypatch.setattr(startup_diagnostics, "scrub_text", unavailable)
    path = _write_failure(tmp_path, f"private api_key={secret}")
    written = path.read_text(encoding="utf-8")
    assert secret not in written
    assert "[REDACTION_UNAVAILABLE]" in written


def test_startup_diagnostics_refuse_reparse_or_symlinked_log_path(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    linked_logs = tmp_path / "logs"
    try:
        linked_logs.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")

    error = RuntimeError("safe error")
    assert startup_diagnostics.write_startup_diagnostic(
        tmp_path, type(error), error, error.__traceback__
    ) is False
    assert list(outside.iterdir()) == []


def test_startup_diagnostics_file_growth_is_bounded(tmp_path):
    path = tmp_path / "logs" / "startup_diagnostics.log"
    path.parent.mkdir(parents=True)
    path.write_text("x" * (startup_diagnostics._MAX_STARTUP_LOG_BYTES + 1), encoding="utf-8")
    error = RuntimeError("new safe error")
    assert startup_diagnostics.write_startup_diagnostic(
        tmp_path, type(error), error, error.__traceback__
    )
    written = path.read_text(encoding="utf-8")
    assert len(path.read_bytes()) < startup_diagnostics._MAX_STARTUP_LOG_BYTES
    assert "[older startup diagnostics truncated]" in written
    assert "new safe error" in written


def test_main_early_exception_hook_uses_only_shared_fail_closed_diagnostics():
    root = Path(__file__).resolve().parents[1]
    main_source = (root / "main.py").read_text(encoding="utf-8")
    start = main_source.index("def _luna_early_excepthook(")
    end = main_source.index("sys.excepthook = _luna_early_excepthook", start)
    hook = main_source[start:end]
    assert "write_startup_diagnostic" in hook
    assert "_luna_scrub" not in main_source
    assert "sys.__excepthook__" not in hook
    assert "startup failure captured" in hook


def test_packaged_build_explicitly_includes_startup_diagnostics():
    root = Path(__file__).resolve().parents[1]
    spec = (root / "VEIO.spec").read_text(encoding="utf-8")
    assert '"modules.foundation.startup_diagnostics"' in spec
