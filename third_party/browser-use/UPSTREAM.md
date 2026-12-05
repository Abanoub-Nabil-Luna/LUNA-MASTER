# Browser-Use upstream snapshot

- Upstream repository: https://github.com/browser-use/browser-use
- Imported upstream commit/tree: `f109c3840bbbc707277928d5ffc0b3d3626f261b`
- Upstream package version at import: `1.0.11`
- License: MIT; the original `LICENSE` file is preserved.
- Imported files: the complete 148-file upstream tree, including source, tests, docs, workflows, lock/config files, and six binary image assets.
- Local path: `third_party/browser-use/`

## Integration status

This is a source-preserving vendor snapshot, not an enabled LUNA runtime dependency. It is deliberately not added to LUNA's base requirements, application imports, startup path, or Windows bundle. The upstream project has its own Python 3.11+ runtime and a separate dependency set, including browser-harness and Pydantic AI integrations.

## Security review notes

The upstream README and implementation explicitly state that the persistent Python REPL is **not a sandbox**. Model-authored Python can access files and start subprocesses. Domain allow/block rules constrain browser navigation but do not sandbox Python networking or all page subresources. The project also contains MCP execution, authentication helpers, upload/download handling, and optional anonymous telemetry.

Therefore:
- Do not run this vendored package in-process with LUNA or with access to LUNA secrets.
- Do not expose its REPL/MCP execution interface to ordinary LUNA tasks.
- Any future integration must use an isolated worker/container, a narrowly allowlisted environment, explicit LUNA approval gates for writes/uploads/downloads and other sensitive actions, and telemetry disabled by default unless separately approved.
- Re-review upstream security changes before updating this snapshot.

## Scope

All upstream files are preserved for inspection and later selective integration. No upstream code was executed during import, and no claim is made that Browser-Use is operationally integrated into LUNA.
