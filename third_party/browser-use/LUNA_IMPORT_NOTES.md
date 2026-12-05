# LUNA integration notes — Browser-Use

## Current status

The upstream Browser-Use source remains a reference snapshot only. LUNA does **not** import or execute Browser-Use's agent loop, Python REPL, MCP server, browser daemon, cloud service, or telemetry.

LUNA now has a separate, LUNA-owned browser adapter in \`modules/core/loky_browser_agent.py\`. It uses optional Playwright, a dedicated LUNA Chromium profile, LUNA's central \`browser\` permission, and the URL/SSRF validator in \`lok_web.py\`. The adapter does not import Browser-Use source files; the snapshot remains available for reviewed follow-up work.

## Potentially useful upstream capabilities

- Chrome DevTools Protocol (CDP) session and tab management
- Accessibility-tree inspection and element targeting
- Browser lifecycle management and bounded worker processes
- Domain allow/block rules and redirect checks
- Browser interaction skills and upstream tests

## Security and integration constraints

1. Do not execute model-generated Python using the upstream REPL as a substitute for LUNA's permission system. The upstream REPL documentation explicitly says it is not a sandbox: code can read local files and interact with the host process environment.
2. Every browser navigation, inspection, click, and text-entry tool in LUNA must pass the central permission gate; browser actions are marked costly and require a live yes/no approval.
3. Use a fresh LUNA-owned browser profile. Do not attach to or copy the user's ordinary Chrome profile, cookies, saved passwords, or local browser state.
4. Keep telemetry, cloud browsing, remote uploads/downloads, CAPTCHA solving, file access, and login/session reuse out of the adapter unless separately reviewed and given dedicated permission scopes.
5. Do not add Browser-Use's full dependency stack to LUNA's primary requirements. Its agent stack includes a model-driven Python REPL and browser-harness dependencies that are not needed by LUNA's narrow adapter.
6. URL validation is applied before navigation and to intercepted HTTP(S) requests, including redirects and subresources. This is an SSRF mitigation, not a network sandbox or a guarantee against every DNS-rebinding scenario.

## Current adapter behavior

- Tools: \`browser_open_page\`, \`browser_inspect_page\`, \`browser_click_element\`, and \`browser_type_text\`.
- All four tools use the existing LUNA \`browser\` permission, require confirmation, and fail closed if the central gate is not configured.
- The browser uses an isolated profile under the user's local application-data directory; it never imports the ordinary Chrome profile.
- Private/local URLs, non-HTTP schemes, file inputs, downloads, and password/token/payment fields are blocked.
- Playwright is optional. Install the optional requirement and run \`python -m playwright install chromium\` before using the feature.
- Unit tests mock the browser runtime. A real Windows Chromium/device test is still required before the capability is marked fully verified.

## Follow-up opportunities

The vendored CDP/accessibility-tree code may still provide useful techniques for stronger element targeting or multi-tab support. Any future extraction must preserve LUNA's central permission flow, audit logging, privacy mode, stop controls, and isolated-browser policy. Run browser tests in isolated temporary profiles and verify that denied operations have no side effects.

## Validation

The Browser-Use snapshot itself is not imported or runtime-tested as part of LUNA. The LUNA-owned Playwright adapter has dedicated tests and is covered by the repository's Windows validation workflow.
