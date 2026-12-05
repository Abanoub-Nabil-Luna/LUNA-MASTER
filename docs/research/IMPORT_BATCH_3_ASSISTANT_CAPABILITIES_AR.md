# Import Batch 3 — Four additional assistant capabilities

Branch: `main`

This batch adds reference snapshots from four public repositories. These are source/documentation imports only; they are not integrated into the LUNA runtime and no feature should be described as active solely because its source is present.

## Projects

1. **Mem0** — https://github.com/mem0ai/mem0 — Apache-2.0. Selected memory orchestration, storage, utility, embedding-base and vector-store-base files. Upstream inspected commit: `cae3d8cda89437863e047a311688d7f44cceef60`.
2. **Qwen Open Computer Use** — https://github.com/QwenLM/open-computer-use — Apache-2.0 with component-specific MIT/MPL notices retained. Selected architecture, authorization, consent, window-inspection and action/session-authorization modules. Upstream inspected commit: `9b38187273f7b5060df03d3914a09f443015601d`. Requires full workspace, native platform drivers and careful permission review.
3. **openWakeWord** — https://github.com/dscripka/openWakeWord — Apache-2.0 code. Selected model, utility and VAD source. Upstream inspected commit: `368c03716d1e92591906a84949bc477f3a834455`. Pre-trained model assets are separately CC BY-NC-SA 4.0; no model assets were imported.
4. **RealtimeSTT** — https://github.com/KoljaB/RealtimeSTT — Apache-2.0; NOTICE retained. Selected recorder, runtime, wake-word, VAD and transcription source. Upstream inspected commit: `3574c247c531b8f6ff1f595b319eb400ba499f82`. ASR engines, model weights and optional backends retain their own license/dependency requirements.

## Imported files

- Mem0: 8 files
- Qwen Open Computer Use: 9 files
- openWakeWord: 6 files
- RealtimeSTT: 9 files
- Total: 32 files

Each project has a local README under `docs/research/imported/<project>/README.md`, and upstream license/notice files are retained where applicable.

## Integration status

All four projects are **reference-only**. No dependencies were installed, no runtime wiring was changed, and no feature-level tests were run. Review compatibility with LUNA's Python/Node/Rust versions, Windows target, existing architecture, privacy/security requirements, and upstream transitive licenses before integrating.
