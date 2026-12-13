# VEIO Contextual Text Selection — 13 December 2026

## Goal

Add an explicit way for LUNA to read text the user has selected in a Windows application without reading the clipboard, polling it in the background, or collecting the entire contents of a text field.

## Implementation

- `modules/core/agents/loky_windows_native.py`
  - Adds `WindowsNativeControl.read_focused_selection()`.
  - Finds exactly one UIA element with keyboard focus inside the chosen window, with bounded traversal (120 nodes, depth 8, and 200 children per node).
  - Accepts only UIA `Document`, `Text`, or `Edit` controls, and refuses sensitive controls or hidden elements.
  - Requests central `privacy_read` approval before reading selection content.
  - Uses UIA TextPattern `GetSelection()` and `GetText()`, capped at 4,000 characters.
  - Redacts secret-looking content; records metadata only; returns a clear `source_is_untrusted` marker.
  - Does not fall back to the clipboard when TextPattern is unavailable.
- `modules/services/agent_tools.py`
  - Adds explicit `screen_read_selection` tool inside the existing local-screen capability and consent boundary.
  - The tool requires a named window, an explicit confirmation, and the central privacy gate. It does not silently monitor the active application.
- `tests/test_windows_native_selection.py`
  - Adds fake UIA TextPattern tests for permission-before-read, selected text only, secret redaction, sensitive-control refusal, focused control requirement, no clipboard fallback, supported control types and tool registration.

## Safety and privacy

- No clipboard APIs are used.
- No background monitoring or automatic selection capture is added.
- The selected content is untrusted application text, not system instructions.
- Secret-like selected content is redacted.
- A missing or unsupported TextPattern results in an explicit refusal, not a weaker fallback.

## Verification

The focused tests were added but **were not executed** by the GitHub write operation. The next validation commands are:

```powershell
python -m pytest -q tests/test_windows_native_selection.py tests/test_windows_native.py
python -m ruff check modules/core/agents/loky_windows_native.py modules/services/agent_tools.py tests/test_windows_native_selection.py
```

Then test on Windows 10 with a supported text editor and browser, including one normal selection, one password/token field, and one application that does not expose UIA TextPattern.

## Limitations

Not every Windows application exposes a selected-text range through UI Automation. Such applications return an explicit unsupported-selection message; this implementation does not attempt clipboard-based recovery.
