# VEIO Windows UIA Safety Hardening — Batch 4

**Date:** 2026-12-13  
**Base:** `409c1246fff28311df76b5014cd4ffbe7e6c9926`  
**Scope:** Windows desktop only

## Changed files

- `modules/core/agents/loky_windows_native.py`
- `modules/services/agent_tools.py`
- `tests/test_windows_native.py`

## What changed

1. UIA path resolution no longer selects the first matching control. It prefers one exact title match when available, rejects multiple remaining matches with a safe description, and refuses levels with more than 200 child controls rather than silently searching only a prefix.
2. Mutating UIA operations verify the selected element is both visible and enabled before consuming the central `app_control` approval.
3. Inspection no longer calls `get_value()` or reads window text from Edit, Document, Text, or Custom controls. These values are represented as unread, not copied into agent context.
4. Password, OTP, token, API-key, authorization, card-number, CVV and related control labels are redacted even when UIA does not set `IsPassword`. `set_text` refuses to write into these sensitive controls.
5. Tool descriptions clarify what local UI inspection can and cannot read.
6. UIA behavior tests use a fake pywinauto boundary so the contract tests can run outside Windows; this does not claim the native COM adapter was tested on Linux.

## Upstream concepts applied

- Windows-MCP: bounded child traversal and explicit UIA/tree limits.
- Microsoft UFO: explicit target validation and hybrid UIA/screenshot grounding ideas.
- LobsterAI: safety classification and precise approval explanation patterns. The actual desktop companion and command-danger reference sources are already present in `third_party/lobsterai`.

## Verification status

Tests were added/updated but **were not executed in this operation**. Required next checks:

```powershell
python -m pytest -q tests/test_windows_native.py tests/test_windows_uia.py tests/test_windows_uia_control_batch.py tests/test_veio_windows_tree.py
python -m ruff check modules/core/agents/loky_windows_native.py modules/services/agent_tools.py tests/test_windows_native.py
```

Then perform live Windows 10 acceptance with ordinary buttons, duplicate labels, hidden/disabled controls, edit controls, and sensitive inputs. Do not mark this batch complete until the actual commands produce evidence.
