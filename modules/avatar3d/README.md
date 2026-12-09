# LUNA full-body avatar runtime

VEIO uses two upstream open-source projects as its 3D avatar foundation. Their original runtime modules, catalogs, tests and MIT license files are vendored under `vendor/`; VEIO only supplies a thin host/decision bridge.

## Pinned upstream components

- **TalkingHead Git tag `v1.7.0`** — package metadata version `1.6.0`, MIT. Full-body Three.js renderer, humanoid animation, idle motion, eye contact, camera views, gesture and speech/lip-sync hooks.
- **MotionEngine `v2.3.2`** — MIT. FACS face compositor, face mood/beat scheduling, separate head and hands channels, confidence thresholds, gesture cooldowns, and speaker-aware Director.
- **Three.js `0.180.0`** — aligned with the TalkingHead v1.7.0 package dependency.

MotionEngine 2.3.2 declares TalkingHead tag v1.7.0 in its development dependency and its upstream adapter contract tests. VEIO therefore pins that exact source tag rather than mixing it with newer TalkingHead main-branch files.

## What VEIO adds

- `modules/core/luna_avatar_host.py`: Qt WebEngine host with a QPainter fallback.
- `modules/avatar3d/src/main.js`: local front-end entry point that loads the vendored TalkingHead and MotionEngine modules and automatically mounts the prepared LUNA model.
- `modules/avatar3d/scripts/prepare-luna-model.mjs`: downloads the pinned MIT model once, verifies its Git object SHA and GLB contract, patches required node names, then caches it locally.
- `modules/avatar3d/assets/LUNA.glb`: generated/cached Rocketbox Female_Adult_07 base avatar (52 ARKit + 15 Oculus visemes); intentionally ignored by Git because the bootstrap retrieves it from a pinned immutable source.
- `modules/avatar3d/src/behavior-bridge.js`: forwards VEIO's independent ARKit eye-blink and gaze/saccade channels into TalkingHead without replacing MotionEngine's facial expression compositor.
- `modules/core/luna_avatar_director.py`: a small adapter that maps VEIO's existing local emotion result into the upstream MotionEngine `Director.apply()` answer contract. It does not implement facial animation, body animation, confidence filtering, or gesture cooldowns.
- Existing VEIO audio playback remains in Qt. The host forwards timed viseme values into the avatar frame; the 3D front end maps supported Oculus/VRM viseme names to TalkingHead morph targets.

The upstream MotionEngine `Director`, `Face`, `Body`, and `TalkingHeadAdapter` are the actual 3D behavior/render path. VEIO does not configure the optional Jev/OpenRouter classifier and does not send conversation text to an external classifier.

## Default LUNA model

The default prototype uses Microsoft Rocketbox Female_Adult_07, converted to a compact 4.48 MB GLB. It contains all 52 ARKit blendshapes and 15 Oculus visemes. The prepare:model script downloads the pinned MIT source once and patches the three node names TalkingHead requires (Armature, LeftEye, RightEye). The model is cached locally and embedded into the desktop renderer at build time; no model download is needed when VEIO is running. See assets/LUNA_MODEL_PROVENANCE.md for the exact upstream commit and licensing.

## Model requirement

Use **تحميل شخصية** to replace the default with another local `.glb` file. It must be a compatible full-body human model with:

- A Mixamo-compatible humanoid skeleton and expected Armature root.
- The 52 ARKit facial blend shapes and 15 Oculus viseme blend shapes used by TalkingHead/MotionEngine.
- A compatible face mesh and complete upper-body/hand rig.

A generic VRM file or face-only GLB is not sufficient. The sample avatar `brunette.glb` is not included because its upstream terms are non-commercial. Supply a model that you own or have permission to use.

The selected replacement GLB is parsed locally through a Blob URL and is never uploaded. The optional **Daily** and **Formal** look slots store a validated GLB Blob locally in the WebEngine profile's IndexedDB store; the active slot is restored on the next launch. Each file is limited to 20 MB. If IndexedDB is unavailable, the bundled default still loads and the look-storage feature reports that it is unavailable.

These are **two complete compatible character-model profiles**, not independent hair/clothing meshes that can be mixed and matched. To use a different hairstyle or outfit today, save a complete compatible GLB that already contains that appearance in the selected slot. A modular wardrobe requires licensed clothing/hair assets rigged and weighted for this exact skeleton; no such redistributable, rig-compatible set was found in the reviewed repositories, so VEIO does not bundle unverified marketplace assets. Qt keeps its lightweight renderer visible until the default GLB and MotionEngine are fully ready, and a failed replacement returns to Qt instead of leaving a blank canvas. The pinned default LUNA model loads automatically on startup.

## Interactions

- **وجه / نصفي / كامل** switches the camera view.
- Drag in the 3D view to orbit; use the mouse wheel to zoom.
- **إعادة ضبط** returns to the upper-body camera view and restores eye contact.
- LUNA's local emotion result is mapped to the upstream MotionEngine Director answer contract.
- MotionEngine decides whether a face/head/hand action passes its catalog, confidence and cooldown rules.
- Existing VEIO viseme events are forwarded to TalkingHead's viseme morph targets.
- Natural blink timing and small gaze shifts from `LunaAvatarBehaviorEngine` are forwarded through the separate ARKit eye morph channels; active channels are reset cleanly when they return to neutral.
- The Qt painter fallback maps MotionEngine expression names such as `tender` and `pensive` to the fallback's supported expression vocabulary, while the 3D path keeps the original upstream answer names.

## Human expressions, gaze and gestures

- `luna-expression-catalog.js` merges LUNA's asymmetric FACS recipes into MotionEngine's existing MIT FACS library rather than modifying the vendored file. The extra recipes include left/right smirks, one-brow beats, embarrassment, uncertainty and a skeptical half-smile.
- `luna-gesture-catalog.js` extends the upstream humanoid hand-pose set with explain, present, soft-emphasis, phone-hold, mug-hold and typing gestures. Existing MotionEngine head and hand channels remain the animation owner.
- `luna-idle-motion.js` adds low-amplitude hips, spine and shoulder settling to the current TalkingHead adapter. It reduces its gain during authored gestures and high-intensity states so posture movement does not fight hand/head animation.
- The Qt painter fallback implements corresponding lightweight explanatory, presenting, emphasis, phone, mug and typing poses; the shared behavior controller decides whether a gesture may start.
- Screen-directed gaze uses the pointer/region coordinates passed by VEIO's existing screen-understanding path. The cloud screen path still requires the existing screen-view permission and private-mode/emergency checks; this feature does not add background screenshots or independent screen recording.

## Local props and appearance profiles

- `luna-scene-props.js` builds a mug, phone and small keyboard from local Three.js primitives and attaches them to the existing RightHand/Hips rig bones. No external models, textures or network assets are downloaded.
- **Daily** and **Formal** profiles each store one complete compatible GLB file locally in IndexedDB. Profile files are not uploaded. The profile switch changes the full character model; independent clothing, hair and accessory mesh swapping is not included yet because it needs a properly licensed, rig-compatible asset set.
- The 3D context menu and model HUD expose profile and prop choices. Prop menus are disabled when the 3D model is not ready; the low-resource painter keeps its own gesture controls.

## Speech-driven body rhythm

- Edge TTS word-boundary timing also drives a restrained prosody timeline for the body: relative pace, punctuation pauses and occasional text-emphasis beats. Local audio engines without word timings use a duration-weighted fallback.
- These are timing/text-derived animation cues, not measured voice pitch, loudness or a claim of acoustic emotion recognition. The TalkingHead path turns occasional emphasis into separate head/hand gesture beats; idle movement remains low-amplitude.

## Speech and language

The pinned TalkingHead v1.7.0 source includes English, German, Finnish, French and Lithuanian lip-sync modules. It does not include an Arabic phonemizer. VEIO now keeps Edge TTS `WordBoundary` offsets/durations as real word-level timing and locally subdivides each Arabic/Latin word into visible mouth-shape classes: bilabial, labiodental, dental, alveolar, velar/uvular, palato-alveolar and vowel groups. Short-vowel marks and shadda influence the estimate; the resulting stream drives the model's Oculus viseme targets and the Qt fallback's mouth opening.

This is deliberately lightweight and adds no speech model or phoneme-alignment service. The word start/end values come from TTS, but the exact timing of consonants and vowels **inside** a word is estimated from graphemes and relative weights. Older TTS builds that expose only sentence boundaries are handled by dividing the sentence interval across visible words. This is more expressive than selecting only visible vowel letters, but it is not a phoneme-level forced aligner; coarticulation and pronunciation still require calibration against recorded Egyptian Arabic samples.

## Development

Requires Node.js 22 and npm:

```powershell
cd modules/avatar3d
npm install --no-audit --no-fund
npm run test:motion
npm run build
```

The build inlines the local scripts/styles into a single HTML page and uses a SHA-256 CSP allowlist. Vite's asset inlining keeps the AudioWorklet local, so Qt WebEngine can keep local-file URL access disabled. No CDN is used in the runtime page.

The Windows workflow is configured to run the eight upstream MotionEngine tests, the VEIO eye-behavior bridge tests, and build this offline page before packaging VEIO. A passing workflow on the latest PR commit is still required before merge.

## Performance

The renderer is configured for a 0.9 pixel ratio and 24 FPS model update target to reduce load on integrated graphics. Actual performance must still be measured on the target Windows machine; a compatible GLB's polygon count and textures strongly affect memory and frame rate.

The Rocketbox Female_Adult_07 model is a technical prototype base, not the final approved LUNA art direction. The generated binary is cached locally and ignored by Git; first preparation requires internet, while subsequent builds and application runtime use the cached/offline asset.


## Full model-preparation and calibration toolchain

The source projects' development tools are included for preparing and tuning a licensed LUNA GLB:

- Original TalkingHead v1.7.0 Blender scripts are under `tools/blender/`: Mixamo bone renaming, model-specific ARKit shape-key renaming, extra blendshape creation and experimental Oculus viseme derivation.
- MotionEngine v2.3.2's original face/body calibration lab is under `vendor/motion-engine/lab/`. It produces expression sheets and gesture filmstrips and measures eyelids, teeth visibility, hand reach and motion speed against the actual GLB.
- The shared prepared model is `assets/LUNA.glb`; run `npm run lab:motion` from this directory. The lab binds to `127.0.0.1`, serves the local avatar assets directory and saves generated sheets under `lab/out/`.
- Run `npm run lint:motion`, `npm run format:check:motion` and `npm run test:motion` to work with the upstream MotionEngine code and tests.

The upstream demo assets are intentionally excluded. MotionEngine's `female_1.glb` is CC BY-NC-SA 4.0; TalkingHead's `brunette.glb` is CC BY-NC 4.0; Mixamo raw FBX sample files have separate distribution restrictions. None of these are suitable as a redistributable VEIO production character.

The exact upstream tags, license files, source file hashes and local adaptations are tracked in `vendor/UPSTREAM_MANIFEST.json`.
