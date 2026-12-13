# Microsoft UFO reference snapshot for VEIO

- Upstream: https://github.com/microsoft/UFO
- Pinned upstream commit: `eae3c0a8d168c47cb10df0652e293e092eda1078`
- License: MIT; preserve `LICENSE`.
- Scope: 11 selected source files from the Windows automation, screenshot/grounding, and Office COM paths.
- Purpose: read-only engineering reference for improving VEIO's existing Windows UIA, computer agent, screenshot grounding, and Office integrations.
- Runtime status: **not imported as a package and not executed by VEIO**. Imports assume the full UFO repository and configuration/dependency graph.
- Compatibility: validate individual patterns against VEIO's supported Python/runtime before any adaptation.
- Safety: all side effects must route through VEIO's central `PermissionManager` and `ApprovalInbox`; do not transplant UFO's confirmation assumptions as a replacement.
- Exact source-to-copy hashes are recorded in `UPSTREAM_BLOB_MANIFEST.tsv`.

## VEIO destinations to review

- `modules/core/agents/loky_windows_uia.py`
- `modules/core/agents/loky_computer_agent.py`
- `modules/core/agents/loky_control_sessions.py`
- `modules/core/integrations/loky_office_package.py`
- `modules/core/features/loky_document_tools.py`

