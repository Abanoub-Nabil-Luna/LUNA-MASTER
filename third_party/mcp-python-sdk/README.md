# MCP Python SDK — selected source reference

**Upstream:** https://github.com/modelcontextprotocol/python-sdk  
**Pinned commit:** `77001c96f9507be0f4d009b83210a384a5e08bda` (5 November 2026)  
**License:** MIT; original `LICENSE` retained.  
**Scope:** 57 exact upstream files: MCP v2 client transports and client/session APIs, the complete selected `mcp-types` package, caching/subscriptions/skills extensions, OAuth and client-credential/identity-assertion helpers, Windows/POSIX process lifecycle, and focused client/transport/auth tests and docs.

## Why this source is useful to VEIO

VEIO's existing `modules/core/luna_integrations.py` contains a LUNA-owned Streamable HTTP MCP client, but it does not provide local `stdio` server transport or a complete OAuth client flow. This official SDK snapshot gives us a proven reference for those missing pieces instead of designing the process lifecycle and OAuth protocol from scratch.

## Strongest pieces to reuse

1. **`source/src/mcp/client/stdio.py`** — subprocess transport, newline JSON-RPC framing, bounded shutdown, cancellation shielding, process-tree termination on POSIX and Windows, and a minimal default environment allowlist.
2. **`source/src/mcp/client/streamable_http.py`** — current Streamable HTTP client transport, session handling, SSE, resumption and same-origin redirect checks.
3. **`source/src/mcp/client/auth/oauth2.py`** — OAuth client provider, token refresh, authorization-code/PKCE patterns and resource validation.
4. **`source/src/mcp/os/win32/utilities.py` + `source/src/mcp/os/posix/utilities.py`** — platform-specific process launch and process-tree shutdown logic.
5. **`tests/client/test_stdio.py`** — transport framing, parse failures, shutdown, cancellation and subprocess-lifecycle test patterns.
6. **`docs/client/transports.md` + `docs/client/oauth-clients.md`** — official integration and security guidance.

## Additional transferred client references

The expanded snapshot now also includes `client.py`, `context.py`, `session_group.py`, `caching.py`, `subscriptions.py`, `extensions/skills.py`, `_input_required.py`, and `_probe.py`, together with focused client, extension, caching, subscription, probe, input-required, session-group, OAuth-extension, and POSIX/Windows stdio lifecycle tests. The official caching and identity-assertion client guides are preserved under `docs/client/`.

## Compatibility boundary

This is a **selected reference snapshot, not a self-contained SDK distribution and not activated in the VEIO runtime**. The snapshot now includes all 11 files in the upstream `src/mcp-types/` package as well as selected client and test files. The overall SDK still depends on other workspace packages and third-party dependencies such as AnyIO, Pydantic and httpx2. Do not copy a single file into `modules/` and assume it will run.

The upstream project requires Python >=3.11. This pinned version is the v2 API line and differs from earlier MCP Python SDK examples; do not combine v1 and v2 snippets or install it unpinned without reviewing the migration guide.

## Required VEIO adaptation before runtime use

- Keep LUNA's central one-use permission approval before MCP initialize/list/call operations; upstream transport does not replace LUNA's permission policy.
- Never pass the entire `.env` or process environment to a child server. Use an explicit per-server environment allowlist; the upstream default allowlist is a good baseline.
- Treat every configured command, argument, cwd and environment variable as untrusted configuration. Resolve executables, constrain allowed paths, reject shell strings, and require owner approval when adding or changing a local server.
- Enforce per-server timeouts, output caps, process count/memory limits and emergency termination; ensure Windows Job Object cleanup remains intact.
- Persist OAuth tokens only through an encrypted OS-backed secret store, never plain JSON or repository files. OAuth registration and redirect callback require explicit user-facing consent and origin validation.
- Treat server tool descriptions, resources, prompts and results as untrusted data. Do not allow them to modify the agent's system instructions or permissions.
- Add LUNA-specific tests for cancellation, server hangs, process-tree cleanup, invalid protocol lines, OAuth callback state/PKCE, token refresh, URL/redirect abuse and permission revocation.

## Files included

Original upstream code and test paths are preserved beneath `source/`; upstream documentation and examples retain their directory structure at project root, alongside the original `LICENSE` and `pyproject.toml`. This snapshot deliberately excludes the server framework, CLI, examples gallery, translations and unrelated server implementations. The selected files are still not a self-contained or activated SDK.
