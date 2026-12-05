# LUNA integration notes — Browser-Use

## Current status

This is a preserved upstream source snapshot only. LUNA has not adopted Browser-Use's agent loop, Python REPL, MCP server, browser daemon, cloud service, or telemetry.

## Potentially useful capabilities

- Chrome DevTools Protocol (CDP) session and tab management
- Accessibility-tree inspection and element targeting
- Browser lifecycle management and bounded worker processes
- Domain allow/block rules and redirect checks
- Browser interaction skills and upstream tests

## Security and integration constraints

1. Do not execute model-generated Python using the upstream REPL as a substitute for LUNA's permission system. The upstream REPL documentation explicitly says it is not a sandbox: code can read local files and interact with the host process environment.
2. Any future browser action must pass through LUNA's central permission gate immediately before the side effect, with explicit user confirmation for sensitive or irreversible operations.
3. Keep browser sessions isolated from the user's normal Chrome profile by default. Do not copy cookies, passwords, or local browser profiles without a specific, separately reviewed consent flow.
4. Review and default-disable upstream telemetry before any runtime adoption; verify all telemetry paths and consent behavior in tests.
5. Do not add upstream dependencies directly to LUNA's primary requirements without a compatibility and packaging review. Upstream pins include its own browser harness and Pydantic AI stack, which may conflict with LUNA's existing environment.
6. Treat cloud browsing, remote uploads/downloads, CAPTCHA solving, file access, and login/session reuse as separate capabilities requiring their own permission scopes and audit events.

## Recommended adoption path

Build a narrow LUNA-owned CDP adapter that reuses only reviewed techniques and tests. Preserve LUNA's existing central permission flow, audit logging, privacy mode, and stop controls. Run browser tests in isolated temporary profiles and verify that denied operations have no side effects.

## Validation

The snapshot itself is not runtime-tested as part of LUNA. Its files are preserved for code review and selective extraction; upstream CI tests have not been run in LUNA's environment.