# VEIO Browser and Replay Upstream Transfer — 13 December 2026

## Files transferred

The following selected upstream files were added as reference-only snapshots, each pinned to an exact upstream commit and accompanied by its original license, import notes, and SHA-1 manifest.

### Stagehand — MIT

Upstream commit: `51350c7584017628b3d17f92b9698c73066c8b5e`

- `packages/sdk-ts/src/stagehand.ts`
- `packages/shared/browser-api/src/batch.ts`
- `packages/extension/controllers/stagehandController.ts`
- `LICENSE`

### Crawl4AI — Apache-2.0

Upstream commit: `4e4bab5d44a7557eb403f137ec589833368a3e38`

- `crawl4ai/async_configs.py`
- `crawl4ai/extraction_strategy.py`
- `docs/md_v2/core/crawler-result.md`
- `docs/md_v2/api/async-webcrawler.md`
- `LICENSE`

No root NOTICE file existed in the pinned source revision.

### OpenAdapt — MIT

Upstream commit: `a0c1b2dc6e03a78440938d79d4cf4f6e6ba77123`

- `packages/flow/openadapt_flow/api.py`
- `packages/flow/openadapt_flow/jit/compile_agent.py`
- `LICENSE`

## Adaptation targets

- Stagehand and Crawl4AI: `modules/core/agents/loky_browser_agent.py`, `modules/core/agents/loky_browser_extract.py`.
- OpenAdapt: `modules/core/agents/loky_control_sessions.py`.

## Existing VEIO capability overlap

The current browser agent already supports isolated Playwright sessions, page inspection, bounded article extraction, schema-based structured extraction, safe lecture scanning, and central one-use browser approvals. The current session replay implementation already logs, previews, filters safe actions, and re-authorizes app/browser actions. The upstream references are intended only to improve these existing systems; they are not additional runtime engines.

## Runtime and safety boundary

- All snapshots under `third_party/*-reference` are inert reference sources, not Python/Node package dependencies.
- Browser pages remain untrusted data. No page-provided instructions may change the system policy or approval gate.
- Do not use Browserbase cloud, Stagehand extension daemons, Crawl4AI model downloads, or OpenAdapt's compiled replay execution as a VEIO runtime dependency without a separate design and explicit tests.
- VEIO's current replay restrictions remain in force: text input, keyboard, shell, drag, and sensitive targets are never replayed by default.
- No ASR/TTS engine is replaced here. The existing optional Sherpa VAD integration is already in VEIO and is separate from ASR/TTS.

## Verification

The GitHub write operation can add source files and manifests but does not execute VEIO's Python tests. Tests and lint have not been claimed as passing. The latest GitHub Actions runs on the previous UIA commit failed before providing steps/logs, so local focused suites and a subsequent CI run remain required.
