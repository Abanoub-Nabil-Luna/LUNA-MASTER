# VEIO Windows Upstream Migration — Batch 1

Date: 2026-12-13
Target: Windows desktop only
Base: main at the time this migration branch was created

## Scope completed in this batch

1. Added modules/core/agents/veio_windows_tree.py, a VEIO-native bounded UIA tree reader. It applies an injected privacy authorization callback, limits nodes/depth/children/output, uses safe structural metadata, omits Edit/Document/Text/Custom values, redacts password and credential-like labels, and reports truncation.
2. Added modules/core/safety/veio_command_risk.py, a Python command classifier inspired by LobsterAI's MIT-licensed commandDanger design. It distinguishes safe/caution/destructive/critical commands, inspects common nested Python/Node/PowerShell command strings, and blocks critical system-destruction commands. It never executes commands or grants permission.
3. Integrated the classifier into both argument-list and shell-string execution paths in loky_computer_agent.py. The existing luna_gate.require("shell", ...) remains mandatory for every shell action; destructive file operations still require explicit approval and critical commands are blocked before execution.
4. Added focused tests for UIA privacy/budgets/authorization and command-risk classification.

## Upstream provenance

- Microsoft UFO — MIT: UIA/visual grounding, app-specific automation, action validation.
- Windows-MCP — MIT: desktop/tree/UIA service layering and bounded tree traversal.
- LobsterAI — MIT: syntax-aware command danger classification and risk explanations.

This batch is a VEIO-native adaptation, not a verbatim copy of Electron/TypeScript sources and not a second MCP server. Existing VEIO contracts and central permissions remain authoritative.

## Not completed by this batch

- Desktop Companion overlay and contextual selection UI.
- Full Office COM workflows and OOXML round-trip editing.
- Stagehand/Crawl4AI browser extraction enhancements.
- Optional Sherpa-ONNX and wake-word runtime benchmarking.
- Broader session recording/replay improvements.

These are separate follow-up batches; the full upstream migration is not claimed complete.

## Verification

Added:
- tests/test_veio_windows_tree.py
- tests/test_veio_command_risk.py

Run locally:
pytest tests/test_veio_windows_tree.py tests/test_veio_command_risk.py tests/test_windows_native.py tests/test_windows_uia_control_batch.py

Then:
ruff check modules/core/agents/veio_windows_tree.py modules/core/safety/veio_command_risk.py modules/core/agents/loky_computer_agent.py tests/test_veio_windows_tree.py tests/test_veio_command_risk.py

The GitHub connector can write source files but cannot execute this repository's local Python test suite. Recent repository PRs report GitHub Actions unavailable due to account billing, so no green CI result is claimed.
