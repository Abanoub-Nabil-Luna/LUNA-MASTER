# OpenEidon reference snapshot retained for LUNA review

- Upstream: https://github.com/Yelt-sk/OpenEidon
- Pinned upstream commit: \`040f2cc70cf817b4cc3c59b33555f4852bf35591\`
- Upstream branch at snapshot time: \`main\`
- License: Apache License 2.0. The original \`LICENSE\` and \`NOTICE\` are preserved unchanged.
- Import destination: \`third_party/openeidon/\`
- Snapshot policy: preserve upstream paths under this folder; do not add this tree to LUNA imports, package dependencies, or startup paths.

## Verified inventory

A recursive comparison against the pinned upstream Git tree found 1,676 upstream blobs:

| Upstream area | Files | Current LUNA copy |
|---|---:|---|
| \`src/openeidon/\` | 777 | All present; original paths preserved |
| \`tests/\` | 519 | All present under this reference folder; not part of LUNA's active pytest collection |
| Rust crates and Cargo manifests | 145 | All present as reference source |
| Markdown/Python documentation | 56 | Present |
| Examples | 25 | Present |
| Scripts | 14 | Present |
| Configurations and persona presets | 10 | Present |
| Deployment recipes | 9 | Present |
| Root project metadata and documentation | 7 | Present (lICENSE, NOTICE, README, CHANGELOG, ROADMAP, CONTRIBUTING, pyproject) |
| Desktop (Tauri) and frontend (React/Vite) text source/configuration | 69 | Present as UI/architecture references only |
| Other project metadata, CI templates, and documentation-site helpers | 19 | Present as nested reference files, not active repository configuration |
| **Verified upstream blobs copied** | **1,650** | **1,650 exact Git blob SHA matches** |

The 26 upstream blobs not copied are intentionally excluded: 25 binary image/icon assets and the 1.8 MB root \`uv.lock\`. They do not add a LUNA runtime capability. LUNA does not require OpenEidon's logos, app icons, screenshots, or its independent dependency lock.

The total folder currently contains 1,651 files: the 1,650 copied upstream blobs plus this LUNA-maintained import note.

## Runtime and activation boundary

- Everything under \`third_party/openeidon/\` is reference material. LUNA does not import or execute the OpenEidon package from this directory.
- The Python source, Rust crates, React frontend, and Tauri desktop shell are preserved for file-by-file comparison. They are not interchangeable with LUNA's current Python/PySide6 architecture.
- The 519 upstream tests are retained for review and selective adaptation. They have not been added to LUNA's active test suite and are not represented as passing LUNA tests.
- Existing LUNA-native systems remain authoritative: \`ToolAgent\`, \`IntegrationHub\`, central permissions, memory, skills, task lifecycle, and proactive reminders.
- The useful scheduler pattern has been adapted into LUNA's own \`modules/learning/proactive_engine.py\` reminder lifecycle. The standalone OpenEidon scheduler/daemon is not launched by LUNA, and background AI/tool prompts are not silently enabled.
- The LUNA-owned Playwright adapter is separate from OpenEidon's browser tools and still uses LUNA's approval and URL-validation boundaries.
- OpenEidon's vendored `src/openeidon/a2a/` client/server target the legacy A2A 0.1 endpoint and message contract; they are reference-only and are not loaded by LUNA. LUNA has a separate constrained adapter for current A2A 1.0 JSON-RPC in `modules/core/luna_integrations.py`, with user-configured agents and one-use network approval.
- No OpenEidon source file is loaded by \`main.py\`, \`LUNA.spec\`, or the standard runtime dependency list by virtue of this snapshot.

## Why some files remain reference-only

1. OpenEidon owns its agent, tool, memory, scheduler, and capability contracts; replacing LUNA's equivalents wholesale would create duplicate registries and bypass LUNA approval semantics.
2. Rust crates and PyO3 bindings would require a deliberate build/ABI integration and Windows packaging changes. They remain available for profiling and selective porting, not compiled into LUNA.
3. The Tauri/React desktop and web UIs are not direct substitutes for the current PySide6 desktop application. Their components can inform future UI work but are not loaded by LUNA.
4. Deployment files, Docker images, service definitions, and CI workflows are nested here as examples only. They do not configure LUNA's own CI or services.
5. External examples and channel integrations can require API credentials, message sending, shell use, or network access. They must be adapted one at a time through LUNA's own permissions and tests.

## Provenance

- Python source and upstream tests were compared by Git blob SHA against the pinned upstream recursive tree.
- The additional Rust, docs, examples, frontend/desktop text files, configs, scripts, deployment recipes, and project metadata were also compared by Git blob SHA.
- Verification result: 1,650 of 1,650 copied upstream blobs match exactly; no missing selected file and no hash mismatch.
- The only non-upstream file in this folder is this import note.
- LUNA A2A adapter note (6 Dec 2026): `src/openeidon/a2a/` follows an older A2A 0.1 API and remains unexecuted reference code. LUNA uses its own constrained A2A 1.0 JSON-RPC adapter in `modules/core/luna_integrations.py`; it is opt-in via `integrations.json`, allows text messages and task retrieval only, and consumes exact one-use network approvals.
