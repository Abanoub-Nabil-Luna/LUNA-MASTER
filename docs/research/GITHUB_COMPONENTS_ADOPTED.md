# GitHub Components Adopted for LUNA MASTER

This record identifies the external projects reviewed and the exact integration boundary.

## 1. Nixtla StatsForecast

- Repository: https://github.com/Nixtla/statsforecast
- License: Apache-2.0
- Version inspected: 2.1.1 (pyproject.toml on the repository's default branch)
- LUNA integration: optional runtime dependency in requirements-optional.txt; loaded lazily by modules/core/luna_forecasting.py.
- Models used: AutoARIMA, AutoETS, Naive, and SeasonalNaive when the series is long enough.
- Capabilities used: point forecasts and model prediction intervals.
- Packaging: LUNA.spec collects StatsForecast only when the optional package is installed in the build environment.
- License text: THIRD_PARTY_LICENSES/StatsForecast-LICENSE.txt.

The numerical forecaster is intentionally optional because StatsForecast brings pandas, SciPy, statsmodels, Fugue, and other dependencies. LUNA's conversational scenario predictor remains available without that package.

## 2. DeepEval

- Repository: https://github.com/confident-ai/deepeval
- License: Apache-2.0
- Reviewed implementation: deepeval/metrics/faithfulness/faithfulness.py and its claim-verdict prompt.
- LUNA integration: the claim extraction and evidence-alignment pattern is implemented in modules/core/luna_accuracy.py using LUNA's existing model router. The DeepEval package itself is not installed or vendored.

The verifier distinguishes supported, contradicted, and not-in-context claims. Missing evidence is not automatically treated as proof that a claim is false.

## 3. SelfCheckGPT

- Repository: https://github.com/potsawee/selfcheckgpt
- License: MIT
- Reviewed implementation: API-prompt consistency method in selfcheckgpt/modeling_selfcheck_apiprompt.py.
- LUNA integration: two alternative answer samples can be compared for consistency when a factual question has no supplied evidence. This is a consistency signal only, not proof of truth. The SelfCheckGPT package itself is not installed or vendored because its standard package pulls in large ML dependencies such as PyTorch, Transformers, spaCy, and BERTScore.

## 4. LUNA-native integration

- modules/core/loky_cognition.py: existing reasoning engine plus scenario prediction and explicit prediction detection.
- modules/core/luna_forecasting.py: StatsForecast adapter and labelled time-series input parser.
- modules/core/luna_accuracy.py: evidence-grounded answer review, self-consistency review, deterministic multiplication correction, Python syntax checking, and one-step correction.
- modules/core/loky_quality_lab.py: persisted verification reports and estimated confidence metadata.
- main.py: routes prediction requests and eligible answers through the corresponding engines.

No third-party component is represented as guaranteeing perfect answers or perfectly accurate forecasts. All review scores are estimates and should be calibrated against LUNA's own labelled evaluation set.


## 5. Mem0 — local Ollama embedding pattern (adapted, not vendored)

- Repository: https://github.com/mem0ai/mem0
- License: Apache-2.0
- Reviewed source: `mem0/embeddings/ollama.py` and the Ollama embedding configuration.
- Decision: do not vendor the Mem0 framework or add its dependency stack. Its Ollama provider depends on Mem0's internal `EmbeddingBase` / configuration types and the `ollama` SDK; adopting the full memory framework would duplicate LUNA's existing store and add a broad dependency surface.
- LUNA-native implementation: `modules/core/loky_embeddings.py::OllamaEmbedder`.
- Behavior: opt-in only via `LOKY_EMBEDDING_PROVIDER=ollama`; uses the existing local Ollama base URL; accepts loopback HTTP only; sends text only to `/api/embed`; never pulls or downloads a model; validates vector count, dimensions and finite values; returns to the existing lexical fallback on error.
- Configuration: `.env.example` documents `LOKY_OLLAMA_EMBEDDING_MODEL` and timeout settings. Install the selected model in Ollama yourself before enabling this provider.
- Tests: `tests/test_ollama_embeddings.py` covers opt-in, loopback restriction, request shape, no automatic model pull, malformed output and preservation of the prior cloud-provider order.

This is an implementation of the useful local-embedding capability, not a copy of Mem0 source code. No Mem0 package dependency is added.


## 6. Gladiator07/JARVIS — Google Calendar read-only adapter

- Repository: https://github.com/Gladiator07/JARVIS
- License: MIT; original license text is retained at `THIRD_PARTY_LICENSES/Gladiator07-JARVIS-MIT.txt`.
- Reviewed source: `Jarvis/features/google_calendar.py`.
- LUNA adaptation: `modules/core/luna_google_calendar.py` plus the IntegrationHub tools in `modules/core/luna_integrations.py`.
- Security changes: removed pickle-based credential loading/storage; uses Google OAuth JSON credentials, the read-only Calendar scope, primary-calendar listing only, bounded date ranges and event output, an explicit network approval, and a token file outside the repository by default.
- Tests: `tests/test_google_calendar_integration.py` uses fakes and does not require a live Google account. A real OAuth consent/read test is still required on the target Windows device.
- Full file-by-file review: `docs/research/JARVIS_FILE_IMPORT_COMPARISON_AR.md`.

## 7. OpenClaw — private-target policy pattern (adapted, not vendored)

- Repository: https://github.com/openclaw/openclaw
- License: MIT.
- Reviewed source: `extensions/browser/src/security-audit.ts` and its use of private-network/IP classification for remote browser-control endpoints.
- Decision: do not import OpenClaw's TypeScript/Node runtime or its large gateway/plugin stack into LUNA's Python desktop application.
- LUNA-native adaptation: `modules/core/luna_integrations.py::_validate_mcp_url` now rejects private, loopback, link-local, reserved and other non-global IP literals for remote HTTPS MCP endpoints; rejects common internal DNS suffixes and legacy numeric IPv4 spellings; preserves explicit HTTP loopback-only endpoints; and keeps HTTP redirects disabled.
- Regression coverage: `tests/test_integrations.py::test_mcp_rejects_private_and_non_public_https_targets`.
- Limitation: the validator does not resolve DNS names or pin resolved addresses to the eventual socket connection. It therefore reduces obvious private-target and URL-literal SSRF paths but is not a complete DNS-rebinding defense or a replacement for a network firewall. Configure only trusted remote MCP hostnames.

## 8. Voice backends — optional LUNA-native integrations

- `dscripka/openWakeWord` — Apache-2.0 for source code. LUNA has an opt-in adapter in `modules/core/lok_wake_word.py` and the package in `requirements-optional.txt`. Activation requires `LOKY_WAKEWORD_BACKEND=openwakeword` plus an already-provisioned local model file in `LOKY_OPENWAKEWORD_MODEL_PATH`. No Arabic “لونا” weights are bundled; upstream pretrained models and feature assets have separate licensing.
- `KoljaB/RealtimeSTT` — Apache-2.0 for its own source; optional engines/VAD/models have their own terms. LUNA's opt-in adapter lives in `modules/core/loky_speech.py::create_realtimestt_recorder`, with dependency `requirements-realtimestt.txt`. It owns microphone capture, requires `LOKY_ASR_BACKEND=realtimestt` and an existing local Faster-Whisper model directory in `LOKY_REALTIME_STT_MODEL_PATH`, and is not the default backend. Contract tests use a fake recorder; real microphone/model latency remains a Windows device test.
- `MohammedAly22/QwenCleo-ASR` — Apache-2.0 code. LUNA has a local-checkpoint adapter in `modules/core/loky_qwencleo.py` and `loky_speech.py`; activation is `LOKY_ASR_BACKEND=qwencleo` with PyTorch, `qwencleo-asr`, and `LOKY_QWENCLEO_MODEL_PATH`. No weights are stored in the repo.
- `MohammedAly22/VoiceTuT-TTS` — Apache-2.0 code. LUNA has an optional adapter in `modules/core/loky_speech.py`; activation is `LOKY_TTS_BACKEND=voicetut` with OmniVoice, PyTorch, `LOKY_VOICETUT_MODEL_PATH`, and `reference_speakers/references.json`. Edge TTS remains the default.
- LUNA-native listener hardening: `modules/core/loky_audio_gate.py::AdaptiveNoiseGate` implements the Platypus (MIT) adaptive noise-floor pattern with hysteresis and skips silent windows before any ASR work; the Arabic whisper-ar backend uses it in `lok_wake_word.py`, the openWakeWord path requires two consecutive frames above threshold, and `wake_word_enabled` now defaults to true while privacy mode, emergency stop, and the capability gates still override it (a saved off state stays off).

These integrations are opt-in and do not claim model quality is verified until an actual local model and microphone/speaker test is completed on the target Windows device.
## 9. OpenEidon — browser-agent and local-first architecture (reference only)

- Repository: https://github.com/Yelt-sk/OpenEidon
- License: Apache-2.0.
- Reviewed areas: `examples/browser_assistant/browser_assistant.py`, `src/openeidon/agents/`, and the Playwright extra in `pyproject.toml`.
- Decision: do not copy the `openeidon` package or its Rust/Python runtime. It uses its own `Eidon` API, message/tool contracts, Rust native extension, and a broad dependency stack that duplicates LUNA's agent loop, memory, MCP, and UI.
- LUNA relation: the browser tool pattern informed review of `modules/core/loky_browser_agent.py`; its implementation is LUNA-owned and does not import OpenEidon code. Its Apache-2.0 code is not vendored.
- Follow-up scheduler adaptation: selected lifecycle ideas (cron, pause/resume, bounded execution history) are implemented in LUNA's existing local reminder engine at `modules/learning/proactive_engine.py` and exposed through `modules/core/luna_capability_runtime.py`. `croniter` is optional. The OpenEidon scheduler itself is not imported; autonomous background execution of arbitrary prompts/tools remains disabled because it would need a fresh LUNA approval contract at execution time.

## 10. Microsoft Playwright Python — optional browser runtime

- Repository: https://github.com/microsoft/playwright-python
- License: Apache-2.0.
- LUNA use: optional dependency `playwright>=1.50,<2.0` in `requirements-optional.txt`, used by `modules/core/loky_browser_agent.py`.
- No browser binary is vendored. On first setup, the user installs Chromium with `python -m playwright install chromium`; when system Chrome exists, the adapter may use it with the LUNA-owned profile directory, not the user's normal Chrome profile.
- Network controls: BrowserContext HTTP routing checks public URLs; Service Workers are blocked because Playwright documents that context routing does not intercept Service Worker-handled requests; `route_web_socket` checks `ws/wss` destinations before connecting.
- Security boundary: a separate browser profile is not an OS sandbox. The browser runs under the user's OS identity; DNS rebinding/TOCTOU and protocols outside these routing hooks (including WebRTC/UDP) are not fully contained. Do not treat this adapter as suitable for untrusted sites on a machine with sensitive data until OS-level isolation and Windows device validation are completed.
- Tests: `tests/test_browser_agent.py` uses fake Playwright objects to test profile settings, network approval, local URL rejection, WebSocket routing, and secret-input restrictions. This does not replace a real Windows browser test.

## 11. pywinauto — Windows UI Automation (adapted and wired)

- Repository: https://github.com/pywinauto/pywinauto
- License: BSD-3-Clause.
- Upstream capability reviewed: Win32 controls and Microsoft UI Automation via `backend="uia"`.
- LUNA-native adapter: `modules/core/loky_windows_uia.py::LUNAWindowsUIInspector`.
- Runtime wiring: `modules/core/luna_integrations.py::IntegrationHub.tool_specs()` creates the adapter on Windows when pywinauto is installed. The same method is called by `main.py::_build_agent_tools`, so the tools are exposed to LUNA's existing ToolAgent.
- Exposed operations: list visible windows and inspect bounded control metadata (role, label, enabled/visible state, control type). No click, typing, invoke, arbitrary code, or text/edit-value read is exposed.
- Permission boundary: each call requires the independent `privacy_read` authorization through LUNA's central gate; private mode omits remote integrations but retains explicitly local-only tools only where declared.
- Dependency: optional `pywinauto>=0.6.9; platform_system == "Windows"` in `requirements-optional.txt`.
- Test boundary: contract and fake-object coverage exists in `tests/test_windows_uia.py`; actual Windows desktop/UIA compatibility still needs a target-device check. This does not change the existing decision not to import Windows-MCP as a remote control daemon.


## 12. LobsterAI Office package safety — adapted, not the live editor

- Repository: https://github.com/netease-youdao/LobsterAI
- License: MIT for LobsterAI's repository snapshot; the vendored copy and its notice remain under `third_party/lobsterai/`. LUNA's `skills/docx`, `skills/xlsx`, and `skills/pptx` are separate Anthropic Skills imports with their own Apache-2.0 provenance records.
- Reviewed areas: `src/main/office/core/officeFileStore.ts`, `src/main/office/core/officeZip.ts`, `src/main/office/word/wordPackage.ts`, `src/main/office/sheet/sheetPackage.ts`, and `src/main/office/slides/slidesPackage.ts`.
- Reuse decision: the Electron/React live editors, IPC/preload bridges, and MCP bridge are not copied into LUNA's Python/PySide runtime. The upstream lifecycle and package-admission patterns are retained as references.
- LUNA-native adaptation: `modules/core/loky_office_package.py` performs bounded OOXML preflight for DOCX/DOCM/XLSX/XLSM/PPTX/PPTM; `DocumentReader` calls it before parsing supported Office files, and `FileSafetyInspector` surfaces reasons why basic rewrite tools should keep a document read-only.
- Guardrails: package size/member/expanded-size/compression-ratio limits; rejects unsafe/duplicate paths, symlinks, encrypted members, invalid package structure, and extension/content-type mismatches; classifies macros, signatures, protection, Word revisions/comments, and external non-hyperlink content.
- Tests: `tests/test_office_package_inspector.py`. GitHub Actions must be checked separately; source presence is not runtime verification.
- Scope: this is input-package safety, not an in-app Word/Excel/PowerPoint editor and not an Office round-trip fidelity guarantee.


## 13. Hermes Agent / Holix — bounded subagent lifecycle (adapted, not vendored)

- Sources: [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) (MIT) and [javded-itres/Holix](https://github.com/javded-itres/Holix) (MIT). Their selected source snapshots and original license notices remain under `docs/research/imported/hermes-agent/` and `docs/research/imported/holix/`.
- Reviewed patterns: explicit task/status/result contracts, resumable state, bounded task history, progress-safe lifecycle transitions, and supervisor-style routing. The upstream implementations rely on their own storage, worker, process, and tool abstractions; they were not copied as drop-in modules.
- VEIO-native result: `modules/core/luna_subagents.py::LunaSubagentManager` stores bounded specialist tasks in `data/state/subagent_tasks.json`, uses atomic replacement, redacts credential-like strings, and records `queued`, `running`, `completed`, `failed`, `interrupted`, and `cancelled` states.
- Runtime wiring: `CapabilityRuntime` binds the manager to the one existing `AGENT_ORCHESTRATOR`; it exposes `create_luna_subagent_task`, `run_luna_subagent_task`, `list_luna_subagent_tasks`, `get_luna_subagent_task`, and `cancel_luna_subagent_task`. Creation, execution/retry, and queued cancellation use the central `fs_write` approval gate; execution is also classified as costly because it consumes a model call.
- Recovery boundary: a task found in `running` after process restart is changed to `interrupted`; it is not automatically replayed. A user/tool request must explicitly retry it. Cancellation is supported only before execution; the manager does not claim to interrupt an in-flight provider request.
- Deliberate exclusions: no background worker or autonomous Cron prompt execution, no child-process/subagent spawning, no shell or independent tool permissions, no Hermes/Holix runtime dependency, and no copied upstream supervisor. Existing recurring reminders continue to use VEIO's ProactiveEngine.
- Tests added: `tests/test_luna_subagents.py` and a capability-registration/execution contract in `tests/test_capability_runtime.py`. CI or local Windows execution is still needed before calling the new behavior verified on the target device.


## 14. Docling — opt-in offline PDF layout and table extraction

- Repository: https://github.com/docling-project/docling
- Reviewed release: `v2.156.0`, published 2026-12-02. Source package license: MIT. The official project supports local conversion to structured Markdown and exposes `DocumentConverter` with per-format `PipelineOptions`.
- Offline contract: the documented path requires pre-fetched model artifacts via `artifacts_path`; remote services are gated by `enable_remote_services=True`. VEIO always sets `enable_remote_services=False` and requires `HF_HUB_OFFLINE=1` plus `TRANSFORMERS_OFFLINE=1` before importing the selected backend.
- VEIO result: `modules/core/luna_docling.py::DoclingPDFReader`, selected only by `VEIO_DOCUMENT_BACKEND=docling`. PDF layout/table extraction is enabled; Docling OCR is disabled to avoid silently invoking a separate OCR model. Existing pypdf/Tesseract extraction remains the default and local Arabic OCR fallback.
- Dependency: `requirements-docling.txt` pins `docling-slim[format-pdf,models-local]==2.156.0`. It is not included in normal app/dev requirements or the default PyInstaller build. No model weights are committed or downloaded by VEIO.
- Licensing boundary: MIT applies to the source package; downloaded model weights and other model assets may have separate terms. Check those terms before provisioning models.
- Verification boundary: `tests/test_luna_docling.py` fakes the upstream SDK to test offline guards, API shape and default routing. A real local model run and Windows performance test remain outstanding.


## 15. OpenEidon security pattern — outbound credential guard (adapted, not vendored)

- Source: OpenEidon security/data-flow patterns (Apache-2.0 source snapshot under `docs/research/imported/`); the original runtime is not installed.
- VEIO implementation: `modules/foundation/outbound_guard.py::find_outbound_secrets`. It uses bounded traversal of tool arguments and detects common OpenAI/Groq/Google/AWS/GitHub/Slack credentials, Bearer tokens, private-key headers, sensitive field names and credential assignments.
- Gate placement: `ToolAgent._permission` scans `network` and `browser` tool arguments **before** the confirmation prompt and central permission grant. Oversized/deep/cyclic payload conditions fail closed. Only credential type labels are returned; matched values are never exposed in the denial message.
- Skill trust: `SkillRegistry.read_resource()` refreshes discovery and trust state on every resource read, so removal of `SKILL.md` or project trust revocation removes access immediately.
- Boundaries: this is a bounded heuristic detector, not a full DLP engine. It does not block ordinary personal information, replace OAuth scope minimization, provide secret storage, or change VEIO's cloud privacy policy.
- Tests: `tests/test_outbound_guard.py`, `tests/test_tool_agent_permission_gate.py`, and `tests/test_agent_skills.py`.


## 16. DuckDB — optional local tabular analytics

- Repository: https://github.com/duckdb/duckdb and Python client: https://github.com/duckdb/duckdb-python.
- Release: DuckDB 2.0.1, pinned in requirements-optional.txt; MIT license retained in THIRD_PARTY_LICENSES/duckdb-MIT.txt.
- LUNA adapter: modules/core/luna_duckdb_analysis.py::LunaDuckDBAnalyzer. It accepts one validated local CSV/Parquet/JSON/JSONL/NDJSON file and returns schema plus aggregate statistics only.
- Security: the model cannot pass SQL. The adapter uses internally generated, quoted aggregate expressions; the DuckDB connection allow-lists the exact source path and private spill directory, disables external access, disables automatic extension installation/community/custom repositories/persistent secrets, and locks configuration before aggregation.
- Permission: analyze_local_dataset_duckdb is registered only when DuckDB is locally installed and the shared local-file guard exists. Every call requires the central privacy_read approval.
- Fallback: the standard-library analyze_local_csv tool remains available without DuckDB; the optional engine is not imported at application startup unless installed.
- Packaging: PyInstaller collects the package only when present and includes the MIT notice. The Windows workflow verifies the notice file.
- Tests: tests/test_luna_duckdb_analysis.py covers supported formats, aggregate-only output, local path scope, size limits, wildcard rejection, column constraints, and quoted paths. The target-device performance benchmark remains outstanding.


## 17. Cursor / Antigravity / Devin — isolated coding workspaces (native Git adaptation)

- References: Cursor Background Agents, Google Antigravity worktrees, and Devin's isolated engineering sessions. These are proprietary products; no proprietary source code or private implementation was copied.
- Decision: use Git's native worktree mechanism rather than import another IDE runtime or create a second repository/agent framework.
- VEIO implementation: `modules/core/luna_git_worktrees.py::LunaGitWorktreeManager`.
- Runtime tools: `create_agent_worktree`, `list_agent_worktrees`, and `remove_agent_worktree`, registered by `modules/core/core_foundation/luna_capability_runtime.py`.
- Workspace boundaries: the source repository must be inside the configured VEIO workspace. Managed worktrees are created in a sibling `.{repository}-veio-worktrees/` directory so they do not nest inside the source worktree.
- Branch policy: VEIO-generated branches use the `veio-agent/*` namespace; the base ref is resolved to a commit SHA before execution.
- Safety: create/remove are marked `fs_write` + `always_confirm`; listing is read-only. No shell execution, code execution, push, merge, branch deletion, or force removal is included. Git refuses to remove a worktree with uncommitted changes.
- Tests: `tests/test_luna_git_worktrees.py` and `tests/test_luna_git_worktree_runtime.py` cover lifecycle, path scoping, branch/ref validation, dirty-worktree preservation, and the permission contract.
- Boundary: this is the isolated workspace foundation, not yet an autonomous multi-agent coding scheduler. A later phase must bind task ownership and tool-agent workspace roots to individual worktrees, then add review/merge gates and Windows end-to-end tests.
