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


## Batch 2 — Windows Office COM bridge

- Added \`modules/core/integrations/loky_office_com.py\`, a VEIO-native, optional pywin32 adapter based on Microsoft UFO's app-specific COM receiver patterns.
- It connects only to an already-running Office process using \`GetActiveObject\`; it never starts Office, opens a file, runs a macro, or automatically saves an edit.
- It lists open documents, reads bounded Word/Excel/PowerPoint previews with credential-pattern redaction, appends Word text, sets one Excel cell, adds one PowerPoint title/content slide, and explicitly saves an existing open document.
- Read operations require central \`privacy_read\`; mutations and explicit save require central \`app_control\` plus the tool's confirmation.
- Registered six local Office tools in \`modules/services/agent_tools.py\`; they appear only on Windows with pywin32 installed and local screen-understanding permissions enabled.
- Declared pywin32 as a Windows-only optional dependency in \`requirements-optional.txt\`.
- Added fake-COM tests for authorization, read bounds, credential redaction, cell bounds, PowerPoint slide insertion, separate save, ambiguous documents, and guarded tool registration. Tests are not claimed as run.

## Batch 3 — Drop files onto the existing floating LUNA companion

- Extended the existing \`LunaFloatingAvatarWindow\` with a file-drop target and visible drop hint; did not replace the current tray, avatar host, window movement, screen clamping, or geometry persistence.
- The drop adapter accepts existing local files only, ignores remote URLs/directories/nonexistent paths, deduplicates paths, and caps each drop at 10 files. It does not read file content.
- The existing companion controller exposes a \`filesDropped\` signal and forwards the same file paths.
- \`main.py\` connects the signal to its existing \`attach_paths()\` workflow. Dropped files enter the current chat's normal attachment bar and are not sent until the user presses Send.
- Existing file classification and document/image extraction remain the single source of truth; no second file-ingestion implementation was added.
- Added tests for local-only path extraction, duplicates, missing files, directories, the 10-file cap, and the main-to-controller attachment wiring.
- Tests have not been run in this GitHub-only environment; run the focused suite on Windows and the full Linux/offscreen suite before merging.
