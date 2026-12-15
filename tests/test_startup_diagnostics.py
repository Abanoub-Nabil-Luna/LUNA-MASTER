from __future__ import annotations

from pathlib import Path

import pytest

import modules.foundation.startup_diagnostics as diagnostics


def _write(tmp_path, message="api_key=sk-1234567890abcdef"):
    return diagnostics.write_startup_diagnostic(
        tmp_path, RuntimeError, RuntimeError(message), None
    )


def test_startup_diagnostic_redacts_exception_and_traceback(tmp_path):
    assert _write(tmp_path)
    content = (tmp_path / "logs" / "startup_diagnostics.log").read_text(encoding="utf-8")
    assert "sk-1234567890abcdef" not in content
    assert "api_key" in content
    assert "[redacted]" in content.lower()


def test_startup_redaction_fails_closed_when_canonical_scrubber_raises(tmp_path, monkeypatch):
    secret = "api_key=sk-1234567890abcdef"

    def fail_scrubber(*args, **kwargs):
        raise RuntimeError("scrubber unavailable")

    monkeypatch.setattr(diagnostics, "scrub_text", fail_scrubber)
    assert diagnostics.redact_startup_text(secret) == "[REDACTION_UNAVAILABLE]"
    assert _write(tmp_path, secret)
    content = (tmp_path / "logs" / "startup_diagnostics.log").read_text(encoding="utf-8")
    assert secret not in content
    assert "sk-1234567890abcdef" not in content
    assert "[REDACTION_UNAVAILABLE]" in content


def test_startup_diagnostic_refuses_symlinked_parent(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    linked = tmp_path / "linked-logs"
    try:
        linked.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")
    # The helper uses a fixed logs/ child, so link the logs component.
    base = tmp_path / "app"
    base.mkdir()
    (base / "logs").symlink_to(outside, target_is_directory=True)
    assert diagnostics.write_startup_diagnostic(
        base, RuntimeError, RuntimeError("safe message"), None
    ) is False
    assert not (outside / "startup_diagnostics.log").exists()


def test_startup_diagnostic_refuses_symlinked_file(tmp_path):
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    outside = tmp_path / "outside.log"
    outside.write_text("keep", encoding="utf-8")
    (log_dir / "startup_diagnostics.log").symlink_to(outside)
    assert diagnostics.write_startup_diagnostic(
        tmp_path, RuntimeError, RuntimeError("safe message"), None
    ) is False
    assert outside.read_text(encoding="utf-8") == "keep"
