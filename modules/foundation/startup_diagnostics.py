# -*- coding: utf-8 -*-
"""Fail-closed startup diagnostics with shared filesystem path protection."""
from __future__ import annotations

import traceback
from datetime import datetime
from pathlib import Path

from .path_safety import has_reparse_component, path_lock
from .secrets import scrub_text

_MAX_STARTUP_DIAGNOSTIC_CHARS = 8_000
_MAX_STARTUP_LOG_BYTES = 1_048_576


def redact_startup_text(value: object, *, max_chars: int = _MAX_STARTUP_DIAGNOSTIC_CHARS) -> str:
    """Never return raw startup text when the canonical scrubber is unavailable."""
    try:
        return scrub_text(str(value or ""), max_chars=max(0, int(max_chars)))
    except Exception:
        return "[REDACTION_UNAVAILABLE]"[:max(0, int(max_chars))]


def write_startup_diagnostic(base_dir, exc_type, exc_value, exc_tb) -> bool:
    """Append a bounded, redacted startup failure unless its path is redirected."""
    base = Path(base_dir)
    target = base / "logs" / "startup_diagnostics.log"
    if has_reparse_component(target):
        return False

    detail = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    safe_message = redact_startup_text(exc_value, max_chars=1_000)
    safe_detail = redact_startup_text(detail, max_chars=_MAX_STARTUP_DIAGNOSTIC_CHARS)
    header = (
        "[startup-unhandled] "
        + datetime.now().astimezone().isoformat()
        + " type="
        + str(getattr(exc_type, "__module__", "unknown"))[:120]
        + "."
        + str(getattr(exc_type, "__name__", "Exception"))[:120]
        + "\nmessage="
        + safe_message
        + "\n"
    )
    record = header + safe_detail + "\n"
    encoded_size = len(record.encode("utf-8"))
    with path_lock(target):
        if has_reparse_component(target):
            return False
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if has_reparse_component(target):
                return False
            # Keep repeated crash loops from growing this diagnostic file forever.
            if target.exists():
                current_size = target.stat().st_size
                if current_size + encoded_size > _MAX_STARTUP_LOG_BYTES:
                    with target.open("w", encoding="utf-8") as stream:
                        stream.write("[older startup diagnostics truncated]\n")
                        stream.flush()
            if has_reparse_component(target):
                return False
            with target.open("a", encoding="utf-8") as stream:
                stream.write(record)
                stream.flush()
        except OSError:
            return False
    return True


__all__ = ["redact_startup_text", "write_startup_diagnostic"]
