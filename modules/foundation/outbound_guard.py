"""Outbound credential guard for LUNA tool calls.

Adapted as a native VEIO component from the data-flow/credential-boundary
ideas studied in OpenEidon security (Apache-2.0 source snapshot). This is a
bounded heuristic detector, not a general-purpose DLP engine.

It blocks credential-like values before a network/browser permission prompt
or approval is created. It deliberately does not block ordinary personal
information: cloud-data routing remains governed by the owner's D-05 policy.
"""
from __future__ import annotations

import re
from typing import Any

_MAX_NODES = 10_000
_MAX_DEPTH = 24
_MAX_TEXT_CHARS = 128_000

_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_key", re.compile(
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----", re.IGNORECASE
    )),
    ("openai_or_compatible_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("groq_key", re.compile(r"\bgsk_[A-Za-z0-9_-]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("bearer_token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}", re.IGNORECASE)),
)
_ASSIGNMENT = re.compile(
    r"\b(api[_-]?key|access[_-]?token|refresh[_-]?token|auth[_-]?token|"
    r"client[_-]?secret|password|passwd|secret|private[_-]?key)\b"
    r"\s*[:=]\s*[\"']?([^\s\"']{16,})",
    re.IGNORECASE,
)
_PLACEHOLDER = re.compile(
    r"^(?:YOUR_[A-Z0-9_]+|\$[A-Z_][A-Z0-9_]*|\[REDACTED[^]]*\])$",
    re.IGNORECASE,
)

_SENSITIVE_FIELD_NAME = re.compile(
    r"^(?:api[_-]?key|access[_-]?token|refresh[_-]?token|auth[_-]?token|"
    r"token|client[_-]?secret|password|passwd|secret|private[_-]?key)$",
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
                safe_key = str(key).replace(".", "_")[:80]
                stack.append((f"{path}.{safe_key}", item, depth + 1))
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


def find_outbound_secrets(payload: Any) -> tuple[str, ...]:
    """Return credential types detected in a payload; never return matched values.

    The scan is deliberately conservative for boundedness: a payload that
    exceeds scan limits is treated as unsafe rather than silently passing.
    """
    found: set[str] = set()
    for _path, text in _strings(payload):
        if text == "__LUNA_SCAN_LIMIT_EXCEEDED__":
            found.add("scan_limit_exceeded")
            break
        field_name = _path.rsplit(".", 1)[-1].split("[", 1)[0]
        if (_SENSITIVE_FIELD_NAME.fullmatch(field_name) and text.strip()
                and not _PLACEHOLDER.fullmatch(text.strip())
                and not (text.strip().isupper() and re.fullmatch(r"[A-Z0-9_]{8,}", text.strip()))):
            found.add("credential_field")
        for label, pattern in _PATTERNS:
            if pattern.search(text):
                found.add(label)
        for match in _ASSIGNMENT.finditer(text):
            value = match.group(2).strip().rstrip(",;")
            # Do not mistake environment-variable names and documented
            # placeholders for actual credentials.
            if value and not _PLACEHOLDER.fullmatch(value) and not (
                value.isupper() and re.fullmatch(r"[A-Z0-9_]{16,}", value)
            ):
                found.add("credential_assignment")
    return tuple(sorted(found))


__all__ = ["find_outbound_secrets"]
