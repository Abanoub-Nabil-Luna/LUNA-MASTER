# Stagehand reference snapshot

- Upstream: https://github.com/browserbase/stagehand
- Pinned commit: `51350c7584017628b3d17f92b9698c73066c8b5e`
- License: MIT; original LICENSE retained.
- Scope: selected TypeScript SDK, browser batch API, and controller files.
- Runtime status: reference only. Not installed or imported by VEIO; the source depends on Stagehand's protocol and TypeScript package graph.
- VEIO adaptation target: `modules/core/agents/loky_browser_agent.py`. Reuse observe → act → verify semantics, schema-backed extraction, bounded batch operations, and explicit result provenance only where stronger than the current Playwright implementation.
- Preserve VEIO's Playwright runtime and central `luna_gate`; do not add a parallel Stagehand agent or require a remote Browserbase service.
- Source blob hashes are recorded in `UPSTREAM_BLOB_MANIFEST.tsv`.
