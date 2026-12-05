# LUNA integration map — Browser-Use

This note maps the upstream modules to potential LUNA use. It is a planning aid; it does not activate these components.

| Upstream area | Potential LUNA value | Integration boundary |
|---|---|---|
| `browser_use/ax.py` | Accessibility-tree reading and element-ID interaction | Adapt behind LUNA's browser adapter and action gate |
| `browser_use/domains.py` | URL normalization, allow/block rules, CDP navigation guard | Reuse policy ideas; test against LUNA's central policy |
| `browser_use/browser/browser.py`, `browser/local.py` | CDP sessions, tabs, browser lifecycle | Keep isolated from existing LUNA browser sessions |
| `browser_use/repl/session.py`, `repl/worker.py` | Persistent worker and timeout/restart handling | Do not use as-is; upstream explicitly says it is not a sandbox |
| `browser_use/mcp/cli_mcp.py` | MCP browser tools | Expose only narrow, approval-gated tools; never unrestricted code execution |
| `browser_use/telemetry/` | Usage telemetry implementation | Keep disabled unless LUNA owner separately approves data flow |
| `tests/ci/` | Regression and compatibility test references | Select and adapt tests; upstream tests require upstream dependencies and browser setup |

## Recommended extraction order

1. Accessibility tree and element targeting.
2. CDP session/tab lifecycle behind LUNA's existing browser abstraction.
3. Domain guard and redirect validation.
4. Worker lifecycle concepts, reimplemented with an actual OS/container isolation boundary.
5. Selected tests adapted to LUNA's own browser and approval-gate contracts.

The upstream package should remain vendored and inactive until those boundaries are implemented and tested.
