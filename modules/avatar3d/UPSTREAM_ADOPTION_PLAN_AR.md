# VEIO / LUNA — Upstream Avatar Adoption and Replacement Plan

Date: 2026-12-11
Target repository: Abanoub-Nabil-Luna/LUNA-MASTER
Base branch: main
Working branch: feat/avatar-upstream-ailis-integration-20261211

## Decision

The avatar work will be upgraded by selective upstream adoption, not by replacing the current renderer blindly and not by restarting the avatar project.

The user's own model file is not a prerequisite. VEIO must ship with a properly licensed, redistributable starter character and retain a path to replace it later.

## Sources inspected

### AILIS
- Repository: https://github.com/haowenGuo/AILIS
- Root project license: MIT.
- Useful implementation areas inspected:
  - src/character/character-runtime.js
  - src/character/character-state-machine.js
  - src/character/behavior-scheduler.js
  - src/character/emotion-mixer.js
  - src/character/motion-library.js
  - src/character/persona-surface.js
  - src/character/scene-director.js
  - src/character/vrm-driver.js
  - src/character/chatvrm-amica-screenplay.js
  - electron/ailis-persona-renderer.cjs
- Adoption candidates: persona surface protocol, task-state machine, behavior scheduler, scene director, motion selection, expression mixing, explicit VRM driver contract.
- Important distinction: the repository's MIT license covers its code, but the checked-in Resources/AILIS.vrm and Resources/AILIS.web.vrm do not have a separately verified model-asset license/attribution record in the inspected repository paths. Do not redistribute either binary until its embedded VRM metadata and upstream asset rights are verified.
- The AILIS renderer's default audio-envelope lip-sync is not phoneme-accurate. Do not replace VEIO's face/viseme contract with an amplitude-only mouth animation.

### xiaoke.ai
- Repository: https://github.com/liupig/xiaokeai
- Root project license: Apache-2.0.
- Adopt selectively: character selection and lifecycle UX, stage/lighting presets, model switching UX, motion library organization, camera/sight interaction, character-life journal concepts.
- Do not import unrelated backend/platform subsystems or heavy features without a Windows 10 / 8 GB RAM impact review.
- Verify each bundled model, motion, texture, and other asset license separately; repository-level Apache-2.0 is not blanket permission for third-party assets.

### Hannah
- Repository: https://github.com/Vanth-Labs/hannah
- Root project license: MIT (verify current upstream before each import).
- Adopt selectively: co-speech gesture scheduling, body-motion layering, interruptible motion priorities, emotion-to-gesture orchestration.
- Do not import English-only phoneme assumptions as Arabic lip-sync.

### ARPA AVATAR
- Repository: https://github.com/ARPAHLS/avatar
- Root project license: MIT (verify current upstream before each import).
- Adopt selectively: transparent always-on-top desktop avatar surface, local control protocol, animation source management, settings UX.
- Keep VEIO's own permission and IPC boundaries.

### Speech / facial animation references
- Inworld TTS viseme timing: https://docs.inworld.ai/tts/capabilities/lipsync
- NVIDIA Audio2Face-3D: https://github.com/NVIDIA/Audio2Face-3D
- Evaluate as replaceable adapters/providers, not as mandatory heavyweight runtime dependencies.

## Current VEIO implementation that must not be discarded

- TalkingHead full-body GLB renderer.
- MotionEngine FACS, expression, head/hand gesture channels and calibration.
- Strict GLB contract requiring actual geometric deformation for all 52 ARKit channels and 15 Oculus visemes.
- HumanMotionBridge and BehaviorBridge.
- Existing Arabic alignment and Qt-owned TTS integration.
- Virtual props, hand/IK calibration, screen focus/gaze, stage presets, and renderer fallback.
- Existing tests and license/provenance records.

Current model provenance is documented in:
- modules/avatar3d/assets/LUNA_MODEL_PROVENANCE.md
- modules/avatar3d/assets/MICROSOFT_ROCKETBOX_LICENSE.md

The currently selected Rocketbox-derived GLB is a compatible, MIT-licensed technical base with 52 ARKit + 15 Oculus channels. Its visual art direction is not approved as the final LUNA identity. It remains the safe fallback until a better external model passes the same technical and legal gates.

## Avatar asset decision

Do not copy AILIS.vrm into VEIO merely because AILIS's code is MIT. The binary model's independent rights were not established during this review.

Candidate alternative: create/select a realistic CC0 model using https://github.com/ffunch/vrm-avatar-maker. Its repository states that its code is MIT and its model assets are CC0. However, its output is VRM 1.0 and advertises five basic mouth shapes, not VEIO's full 52 ARKit + 15 Oculus contract. It is therefore a candidate source, not an approved drop-in replacement. A conversion/retargeting and real deformation validation are mandatory.

A replacement model is approved only when all of these pass:
1. Independent asset license and redistribution rights are recorded.
2. Full-body humanoid skeleton maps to the required bones.
3. Every required face channel has real vertex deformation, not a placeholder.
4. The model stays within VEIO's size and memory budget.
5. It renders in the actual Windows WebEngine build.
6. Arabic speech, expressions, gaze, blink, breathing, and gestures are visually calibrated.

## Integration sequence

1. Port selected AILIS character-runtime modules under a dedicated upstream namespace, retaining MIT notice and pinned source commit.
2. Add an adapter between VEIO's existing persona/task payload and the AILIS-style normalized persona surface. Preserve VEIO field names and backward compatibility.
3. Connect task state, expression mix, scene mood, gesture selection, and idle behavior to the existing TalkingHead + MotionEngine driver.
4. Add Hannah-style co-speech gesture scheduling only where it does not conflict with MotionEngine ownership or VEIO's existing human-motion bridge.
5. Improve stage, model-switching, and desktop overlay UX using xiaoke.ai / ARPA patterns without importing their entire applications.
6. Add a CC0 character candidate and run it through the GLB conversion/validation gate. Keep Rocketbox as fallback until the new model passes.
7. Evaluate real-time viseme timing providers against Arabic Egyptian TTS. Keep the current Qt playback path and avoid a WebAudio-only dependency unless a tested bridge exists.
8. Run focused unit tests, avatar package tests, full repository tests, Windows build/smoke tests, then actual device acceptance.

## Non-goals / safety rails

- Do not wholesale merge another desktop companion.
- Do not replace a working engine with an untested engine based on stars or screenshots.
- Do not copy a competitor's model, motion pack, textures, or other binary assets without checking their individual terms.
- Do not claim Windows visual acceptance, Arabic phoneme accuracy, or performance benchmarks until measured on the target device.
- Keep VEIO as the product name and LUNA as the character/persona name.
- Keep main as the canonical branch; use this fresh branch for reviewable, selective adoption.

## Implementation progress (2026-12-11)

- Selected AILIS modules are vendored at pinned source commit `361a733e1a613eec7e63d334b48ff18d8c23a6c1`, with AILIS and ChatVRM/Amica license notices retained.
- `AilisPersonaAdapter` is now connected to the live `main.js` payload path. Supported emotion states are routed to the existing MotionEngine FACS catalog; supported gesture intents are mapped to existing gestures; scene mood changes the avatar stage background.
- Arabic emotion keyword detection was corrected to use Unicode letter boundaries (ASCII `\\b` does not correctly delimit Arabic words).
- This is an incremental integration, not a claim of full scene-lighting/camera integration or full AILIS behavior-scheduler adoption. The AILIS behavior scheduler directly targets a VRM runtime and remains isolated until a safe TalkingHead-compatible adapter is justified.
- GitHub Actions runs `48825745143` (attempt 2) and `48826714997` both failed before any workflow step started. The Windows and Ubuntu jobs reported `runner_id: 0`, empty `steps` arrays, and one-to-two-second start/completion windows; the package job was skipped. Job-log downloads returned `BlobNotFound`. This strongly indicates runner-allocation / Actions infrastructure failure rather than a test assertion, but it does not prove the code passes. CI remains unverified; keep the PR draft until real steps execute and required checks pass.

## Updated replacement-model decision (2026-12-11)

A stronger model candidate was found after the first plan: `Attractor Mechanic` from `s0ck3t/VideoIntoBlenderModel`. Its upstream asset register identifies the FBX as CC0-1.0 and reports a 61-bone humanoid rig, 52 ARKit shape keys, 28,607 vertices, 63,995 polygons and a 4K diffuse texture. It is now the leading conversion candidate. The 4K texture should be reduced to 1K/2K for VEIO's low-memory Windows target, while preserving all shape keys and validating all face deformations. The asset is not yet copied or selected as the default model. See `modules/avatar3d/AVATAR_ASSET_CANDIDATES_AR.md` for the comparison with HumanForge and TLTMedia VALID. The detailed non-destructive inspection, strict GLB contract, known conversion hazards, and acceptance sequence are in `modules/avatar3d/ATTRACTOR_MECHANIC_CONVERSION_PLAN_AR.md`. The existing Rocketbox converter must not be run directly on Attractor; it is source-specific.

The HumanForge realistic-human pipeline remains a strong alternate because it offers CC0 assets and an approximately 3 MB GLB export, but its checked manifest exposes 34 named expression units, not the 52 required by VEIO. The earlier VRM Avatar Maker candidate is therefore no longer the leading replacement path.
