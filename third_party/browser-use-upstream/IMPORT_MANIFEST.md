# Browser-Use vendored source snapshot

- Upstream repository: https://github.com/browser-use/browser-use
- Upstream commit: `f109c3840bbbc707277928d5ffc0b3d3626f261b`
- License: MIT; exact upstream license retained at `LICENSE`.
- Files copied: 148 tracked files, including Python modules, tests, skills, examples, configuration, CI templates, static images/SVGs, and the original `uv.lock`.
- Aggregate original file size: 3,105,013 bytes.
- Original executable file modes are preserved.

## Import boundary

This is a source snapshot stored under `third_party/browser-use-upstream/`. It is not installed as a dependency, added to LUNA's runtime imports, or launched automatically. Its own README, project metadata, scripts, telemetry implementation, REPL, MCP server, cloud integration, and tests are preserved for further review.

Before using any part in LUNA's active runtime, review its dependency graph and relevant security boundaries. In particular, the upstream REPL is not a sandbox; do not expose it to model-generated code without an independently enforced OS-level isolation layer. Review network/domain policy, login/session storage, telemetry, remote uploads, and cloud endpoints before activation.

The import preserves upstream files; it does not certify that the upstream project is safe to run in LUNA or that its tests pass in LUNA's environment.
