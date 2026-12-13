# Windows-MCP reference snapshot for VEIO

- Upstream: https://github.com/CursorTouch/Windows-MCP
- Pinned upstream commit: `81f7d27831ea49aaeccfac983270823d3b21fadb`
- License: MIT; preserve `LICENSE.md`.
- Scope: selected desktop, accessibility-tree, and UIA implementation files only.
- Runtime status: **reference only**. This tree is not a Python package dependency and is not imported by VEIO.
- Compatibility warning: this upstream revision requires Python `>=3.14`; VEIO's existing interpreter must not be upgraded just to use the snapshot.
- Security warning: the upstream project explicitly describes direct system access without sandboxing or a comprehensive audit log. Do not embed its unrestricted tool surface.
- Adaptation boundary: take bounded tree traversal, UIA pattern handling, control metadata, error recovery and screenshot ideas; route every action through VEIO's central permissions and user approval.
- `UPSTREAM_PYPROJECT.toml` is included for provenance only and must not be merged into VEIO's active project configuration.
- Exact source-to-copy hashes are recorded in `UPSTREAM_BLOB_MANIFEST.tsv`.

## VEIO destinations to review

- `modules/core/agents/loky_windows_uia.py`
- `modules/core/agents/loky_computer_agent.py`
- `modules/core/agents/loky_control_sessions.py`

