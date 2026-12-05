# LobsterAI source bundle copied for LUNA review

- Upstream: https://github.com/netease-youdao/LobsterAI
- Upstream branch: `main` at pinned commit
- Upstream commit: `83a7279d04da521d09a43b5119c74dba3659853d`
- Upstream license: MIT (see `LICENSE`)
- Imported into: `third_party/lobsterai/`
- Scope: 309 selected upstream files retained unchanged, with matching Git blob SHA-1 values, from 4322 upstream files. The remaining 4013 upstream files are intentionally not mirrored; this is a reviewed subset, not a complete clone.
- New reference areas added in the latest import: command-safety rules and tests; safe recursive tree removal; atomic file replacement; log sanitization; skill-security scanning and prompt-audit rules; Office OOXML document/sheet/slides package handling, safety checks, editing bridges, and Word font metrics.
- Earlier selected areas retained: agent orchestration, browser/computer use, credential approval, conversation, context cleanup, MCP, memory, permissions, skills, scheduled tasks, common/shared source and relevant tests.
- Runtime status: reference bundle only. Electron/TypeScript files are not wired into LUNA's Python/PySide runtime.
- Model/policy note: imported upstream files are unchanged. The only LUNA-authored provenance files are `IMPORT_NOTES.md` and `UPSTREAM_BLOB_MANIFEST.tsv`.
- Integrity check: each selected upstream file's Git blob SHA-1 was compared against the pinned upstream Git tree before manifest generation.

See `UPSTREAM_BLOB_MANIFEST.tsv` for the exact per-file blob SHA-1 and relative path.
