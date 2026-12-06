# LobsterAI source bundle copied for LUNA review

- Upstream: https://github.com/netease-youdao/LobsterAI
- Upstream branch: `main` at pinned commit
- Upstream commit: `83a7279d04da521d09a43b5119c74dba3659853d`
- Upstream license: MIT (see `LICENSE`); the included `SKILLs/skill-creator/LICENSE.txt` preserves that subpackage's separate Apache-2.0 license.
- Imported into: `third_party/lobsterai/`
- Scope: 480 selected upstream files retained unchanged, with matching Git blob SHA-1 values, from 4,322 upstream files. The remaining 3,852 files are intentionally not mirrored; this is a reviewed subset, not a complete clone.
- Original selected areas (309 files): agent orchestration, browser/computer use, command safety, credential approval, conversation/context cleanup, MCP, memory, permissions, skills, scheduled tasks, Office OOXML document/sheet/slides package handling, editing bridges, Word font metrics, and relevant tests.
- Additional selected areas (161 files):
  - Desktop Companion: 133 upstream files across main-process context/selection/clipboard/screenshot/foreground-app logic, renderer components, shared contracts, and tests.
  - Skill Creator: 18 upstream files, including its SKILL guide, evaluator/grader/comparator agents, schema reference, benchmark/evaluation/report scripts, and viewer assets. Its Apache-2.0 LICENSE.txt is retained in-place.
  - IMAP/SMTP email skill: 10 upstream files, including its guide, configuration, IMAP/SMTP scripts, attachment storage, package metadata, and setup script.
- Runtime status: reference bundle only. The Electron/React/TypeScript Desktop Companion code is not wired into LUNA's Python/PySide runtime. Skill Creator scripts are not executed by the SkillRegistry. IMAP/SMTP scripts are not installed, loaded, or run automatically.
- Safety boundary: email access and sending remain disabled unless separately adapted through LUNA's credential handling, explicit user approval, and auditable network/action gates. Clipboard, screenshots, selected text, and foreground-app context require a separate privacy review before runtime adaptation.
- Model/policy note: imported upstream files are unchanged. The LUNA-maintained provenance files are `IMPORT_NOTES.md` and `UPSTREAM_BLOB_MANIFEST.tsv`.
- Integrity check: all 161 newly selected files were fetched from the pinned upstream commit; each Git blob SHA-1 in the resulting LUNA tree was verified against the upstream recursive tree after transfer.

See `UPSTREAM_BLOB_MANIFEST.tsv` for the exact per-file blob SHA-1 and relative path.

## Follow-up reference tests added (10 upstream files)

A second review of the pinned source tree added ten additional MIT-covered test files:
- command safety;
- Agent Skill frontmatter and payload handling;
- skill security rules and prompt auditing;
- MCP tool filtering and sync helpers;
- Office GUI guard behavior;
- DOCX cowork delivery;
- XLSX formula recalculation.

They remain upstream tests/reference code only; they are not added to VEIO's pytest suite and are not claimed to pass against VEIO.

## Office skill license exclusion

The upstream `SKILLs/docx/`, `SKILLs/pptx/` and `SKILLs/xlsx/` directories contain separate Anthropic proprietary `LICENSE.txt` files. The terms prohibit extracting/retaining copies outside the service, reproduction, derivative works and distribution. Those skill guides, scripts, schemas and validators were therefore **not copied** into this repository. Do not treat the root MIT license as applying to those separately licensed skill materials. VEIO's own Office skills and its independent OOXML package inspector remain authoritative.
