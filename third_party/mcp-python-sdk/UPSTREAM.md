# Upstream provenance

- Repository: https://github.com/modelcontextprotocol/python-sdk
- Pinned commit: `77001c96f9507be0f4d009b83210a384a5e08bda`
- Branch: `main`
- Reviewed: 6 December 2026
- License: MIT (see LICENSE).
- Selected source files are references only; they are not imported by VEIO at runtime.
- Selected upstream paths:
  - `LICENSE`
  - `pyproject.toml`
  - `src/mcp/client/stdio.py`
  - `src/mcp/client/streamable_http.py`
  - `src/mcp/client/auth/oauth2.py`
  - `src/mcp/client/auth/__init__.py`
  - `src/mcp/client/_transport.py`
  - `src/mcp/client/session.py`
  - `src/mcp/os/posix/utilities.py`
  - `src/mcp/os/win32/utilities.py`
  - `src/mcp/shared/message.py`
  - `src/mcp/shared/auth.py`
  - `docs/client/transports.md`
  - `docs/client/oauth-clients.md`
  - `examples/snippets/clients/stdio_client.py`
  - `tests/client/test_stdio.py`
- The SDK is a multi-package workspace and requires its `mcp-types` package and third-party dependencies; the selected subset is not independently runnable.

- Additional files from the pinned tree (all exact SHA-verified in `UPSTREAM_BLOB_MANIFEST.tsv`):
  - The complete selected `src/mcp-types/` package: README, pyproject, wire/types/JSON-RPC/method definitions, version packages and typing marker.
  - Client auth additions: `src/mcp/client/auth/exceptions.py`, `src/mcp/client/auth/utils.py`, and the client-credentials and identity-assertion auth extensions.
  - Additional tests: bearer auth, OAuth flow/lifecycle, and Windows stdio process lifecycle.
- The current exact-copy manifest contains 59 upstream files. The initial notes above list the first selected transport files; the manifest is the authoritative complete list.

- Additional selected client/session sources: `src/mcp/client/client.py`, `context.py`, `session_group.py`, `caching.py`, `subscriptions.py`, `extensions/skills.py`, `_input_required.py`, and `_probe.py`.
- Additional official client guidance: `docs/client/caching.md` and `docs/client/identity-assertion.md`.
- Additional client and process-lifecycle tests: client, extensions, cache, subscription, probe, input-required, session-group, OAuth client-credentials/identity-assertion, and POSIX stdio lifecycle tests. All exact upstream blob IDs are recorded in `UPSTREAM_BLOB_MANIFEST.tsv`.
