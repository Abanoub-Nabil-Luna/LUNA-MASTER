# LUNA integration map — Browser-Use

This note maps upstream modules to the LUNA-owned browser runtime. Selected patterns have been adapted and wired; the upstream Browser-Use agent loop and REPL remain inactive.

| Upstream area | Potential LUNA value | Integration boundary |
|---|---|---|
| `browser_use/ax.py` | Accessibility-tree reading and element-ID interaction | LUNA now provides a bounded DOM/ARIA accessibility snapshot (roles, names, headings, landmarks, checked/expanded state) behind its existing browser gate; raw CDP AX worker remains reference-only |
| `browser_use/domains.py` | URL normalization, allow/block rules, CDP navigation guard | Reuse policy ideas; test against LUNA's central policy |
| `browser_use/browser/browser.py`, `browser/local.py` | CDP sessions, tabs, browser lifecycle | Keep isolated from existing LUNA browser sessions |
| `browser_use/repl/session.py`, `repl/worker.py` | Persistent worker and timeout/restart handling | Do not use as-is; upstream explicitly says it is not a sandbox |
| `browser_use/mcp/cli_mcp.py` | MCP browser tools | Expose only narrow, approval-gated tools; never unrestricted code execution |
| `browser_use/telemetry/` | Usage telemetry implementation | Keep disabled unless LUNA owner separately approves data flow |
| `tests/ci/` | Regression and compatibility test references | Select and adapt tests; upstream tests require upstream dependencies and browser setup |

## Current LUNA runtime adoption

- `modules/core/loky_browser_agent.py` is the sole browser runtime used by LUNA. It uses a dedicated LUNA profile, Playwright network and WebSocket guards, URL validation, and one-use central permission approvals.
- `browser_inspect_page` now returns a bounded accessibility-oriented snapshot: accessible names, roles, headings, landmarks, and selected/checked/expanded state. It does not return current form values or URL query/hash strings.
- `browser_click_element` and `browser_type_text` continue using current inspected IDs. Password/token/payment and file inputs remain blocked; each action requires approval.
- The upstream `browser_use/ax.py` relies on a dedicated browser-harness daemon, CDP event buffering, and a persistent Python REPL. Those components are not imported or executed by LUNA.

## Remaining upstream-only areas

1. Extend the LUNA-owned accessibility snapshot only when a concrete missing browser interaction is demonstrated.
2. Keep browser session and navigation lifecycle inside the existing LUNA Playwright adapter.
3. Continue adapting additional network checks only with tests for HTTP, redirects, WebSockets, DNS, and local/private targets.
4. Do not adopt the upstream persistent REPL or treat a separate profile as an OS sandbox.
5. Adapt selected upstream regression cases into LUNA tests; never run the upstream test suite as if it were the LUNA runtime.

The upstream package should remain vendored and inactive until those boundaries are implemented and tested.
