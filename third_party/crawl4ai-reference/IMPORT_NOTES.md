# Crawl4AI reference snapshot

- Upstream: https://github.com/unclecode/crawl4ai
- Pinned commit: `4e4bab5d44a7557eb403f137ec589833368a3e38`
- License: Apache-2.0; original LICENSE retained. No root NOTICE file existed at the pinned commit.
- Scope: selected crawler configuration/extraction source and crawler-result/API references.
- Runtime status: reference only. Not added to requirements and not imported by VEIO.
- VEIO adaptation target: `modules/core/agents/loky_browser_agent.py` and `modules/core/agents/loky_browser_extract.py`. Borrow bounded crawl configuration, explicit cache/timeouts, raw-vs-clean-vs-fit content separation, schema-backed extraction, and structured provenance only where stronger than current VEIO code.
- Do not start a second browser process or add model downloads/binaries as part of this snapshot.
- Crawled page contents remain untrusted data; they cannot change permissions, tools, or system policy.
- Source blob hashes are recorded in `UPSTREAM_BLOB_MANIFEST.tsv`.
