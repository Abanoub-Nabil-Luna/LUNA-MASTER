"""Outbound credential guard for VEIO tool calls.

Adapted as a native VEIO component from the credential-boundary ideas reviewed
in OpenEidon security (Apache-2.0 source snapshot). This is a bounded heuristic
detector, not a general-purpose DLP engine.

It blocks credential-like values before a network/browser permission prompt or
central approval is created. It deliberately does not block ordinary personal
information; cloud-data routing remains governed by VEIO's privacy policy.
"""
from __future__ import annotations

import re
from typing import Any

# أنماط التوكينات المعروفة مصدرها المركزي (foundation.secrets — المرحلة 2):
# نفس الأسماء المتعاقد عليها، مع عتبات أدق (sk-/gsk_ ≥16).
from modules.foundation.secrets import (
    SECRET_ASSIGNMENT_PATTERN,
    TOKEN_PATTERNS,
    is_sensitive_log_key,
)


_MAX_NODES = 10_000
_MAX_DEPTH = 24
_MAX_TEXT_CHARS = 128_000

_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = TOKEN_PATTERNS
# Mapping keys are identifiers: a credential embedded after an underscore
# ("settings_ghp_...") must still be detected, so key scans drop the leading
# word-boundary that prose scanning relies on.
_KEY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (label, re.compile(pattern.pattern[2:] if pattern.pattern.startswith("\\b") else pattern.pattern))
    for label, pattern in TOKEN_PATTERNS
)
_PLACEHOLDER = re.compile(
    r"^(?:YOUR_[A-Z0-9_]+|\$[A-Z_][A-Z0-9_]*|\[REDACTED[^]]*\]|DO_NOT_PERSIST)$",
    re.IGNORECASE,
)

def _strings(payload: Any):
    """Yield bounded (field path, string) pairs without serializing secrets."""
    stack: list[tuple[str, Any, int]] = [("$", payload, 0)]
    visited: set[int] = set()
    nodes = 0
    while stack:
        path, value, depth = stack.pop()
        nodes += 1
        if nodes > _MAX_NODES or depth > _MAX_DEPTH:
            yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
            return
        if isinstance(value, str):
            if len(value) > _MAX_TEXT_CHARS:
                yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
                return
            yield path, value
            continue
        if isinstance(value, dict):
            identity = id(value)
            if identity in visited:
                continue
            visited.add(identity)
            for index, (key, item) in enumerate(value.items()):
                if index >= _MAX_NODES:
                    yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
                    return
                try:
                    raw_key = str(key)
                except Exception:
                    yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
                    return
                if len(raw_key) > _MAX_TEXT_CHARS:
                    yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
                    return
                safe_key = raw_key.replace(".", "_")[:80]
                stack.append((f"{path}.{safe_key}", item, depth + 1))
                # Keys themselves can contain provider or platform credentials.
                stack.append((f"{path}.__key__", raw_key, depth + 1))
        elif isinstance(value, (bytes, bytearray)):
            if len(value) > _MAX_TEXT_CHARS:
                yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
                return
            yield path, bytes(value).decode("utf-8", errors="replace")
        elif isinstance(value, (list, tuple)):
            identity = id(value)
            if identity in visited:
                continue
            visited.add(identity)
            for index, item in enumerate(value):
                if index >= _MAX_NODES:
                    yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
                    return
                stack.append((f"{path}[{index}]", item, depth + 1))
        elif value is not None and not isinstance(value, (bool, int, float)):
            # Unsupported object types may hide credentials in attributes or custom
            # serializers. Do not silently approve them for an outbound boundary.
            yield ("$", "__LUNA_SCAN_LIMIT_EXCEEDED__")
            return


def find_outbound_secrets(payload: Any) -> tuple[str, ...]:
    """Return detected credential types without returning matched values.

    A payload that exceeds traversal limits is treated as unsafe rather than
    silently passing the outbound boundary.
    """
    found: set[str] = set()
    for field_path, value in _strings(payload):
        if value == "__LUNA_SCAN_LIMIT_EXCEEDED__":
            found.add("scan_limit_exceeded")
            break
        is_mapping_key = field_path.endswith(".__key__")
        scan_patterns = _KEY_PATTERNS if is_mapping_key else _PATTERNS
        field_name = field_path.rsplit(".", 1)[-1].split("[", 1)[0]
        if (
            not is_mapping_key
            and is_sensitive_log_key(field_name)
            and value.strip()
            and not _PLACEHOLDER.fullmatch(value.strip())
        ):
            found.add("credential_field")
        for label, pattern in scan_patterns:
            if pattern.search(value):
                found.add(label)
        for match in SECRET_ASSIGNMENT_PATTERN.finditer(value):
            assignment_value = next(
                (part for part in match.groups()[2:] if part is not None),
                "",
            ).strip()
            if assignment_value and not _PLACEHOLDER.fullmatch(assignment_value):
                found.add("credential_assignment")
    return tuple(sorted(found))


__all__ = ["find_outbound_secrets"]
