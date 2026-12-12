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

The default prototype uses Microsoft Rocketbox Female_Adult_07, converted to a compact 4.48 MB GLB. It contains all 52 ARKit blendshapes and 15 Oculus visemes. The prepare:model script downloads the pinned MIT source once and patches the three node names TalkingHead requires (Armature, LeftEye, RightEye). The model is cached locally and embedded into the desktop renderer at build time; no model download is needed when VEIO is running. See assets/LUNA_MODEL_PROVENANCE.md for the exact upstream commit and licensing. The current stronger CC0 conversion candidate is Attractor Mechanic; it is not yet the default. Its non-destructive FBX inspection and conversion gates are documented in [ATTRACTOR_MECHANIC_CONVERSION_PLAN_AR.md](ATTRACTOR_MECHANIC_CONVERSION_PLAN_AR.md).

## Final LUNA character export gate

The recipe and the actual export are separate artifacts. Reopen the approved recipe in the [VRM Avatar Maker](https://avatars.somanyrooms.com/editor/#r=VVDLboMwEPyX7dWqgCaE5pZDpR6q3nqOFljAivFGtkkURfx7_QgouXnWM7Mze4cLGStZwz4XQK10bGAPhws6NF8JCtA4kp_-_P0ePKq5vcH-Dj3pljw7E4C9_eN6WAcbKNSqgScCXZD25BBhsKSuyMbFCHce7HaGUCRSGgwalZB-U8C7AnqYPKsY6-hZc0rEJQPSnlGXQj6_PVhq9axYUCurTL_w4oTdBbdwvBQLHusxxWE3grNvlnvoHkFFyC2-OZReoDfK91Kh915Mk6bAZKQfxlCE27gF6htSFXggO65cmT66RH0NGIio6kqEft7CRdXOb4vDqyczwuyA4cizqWPR9Rn7y4Znb2mJy8dsQTTedQNxxlwJav8eI-q47Bs-qp-K4six2G4kqe7SsxfyZ-VttiG4kapXplPtHqrKg-PG2e_wE), verify the body/face/outfit in its preview, then use **Download as GLB**. The maker's published output preserves the features it creates, but documents mouth shapes `aa/ih/ou/ee/oh`, blinking and expressions; that does not prove it contains VEIO's full 52 ARKit channels and 15 Oculus visemes. Those must be checked in the exported file. See the maker's [project and export description](https://github.com/ffunch/vrm-avatar-maker).

The GLB contract unit tests can run without downloading the prototype model, after `npm install`:

```powershell
npm run test:contract
```

Before replacing the technical Rocketbox prototype, run this read-only contract check from `modules/avatar3d`:

```powershell
npm run validate:final -- "C:\path\to\LUNA_FINAL.glb"
```

The validator checks the GLB 2.0 JSON/chunk structure, embedded resources, dense and sparse bufferView/accessor bounds, the `Armature` scene root, the required TalkingHead body joints and breathing support, a complete skinned humanoid face mesh, and all 52 ARKit plus 15 Oculus viseme names. Eye control must be real: either paired eye joints are present in the face skin, or all eight ARKit `eyeLook*` morphs must deform face vertices. Every non-silence facial target must contain non-zero vertex `POSITION` deformation; the intentionally neutral `viseme_sil` is the sole exception. Normal-only changes and malformed/out-of-range accessors do not pass. A filename or morph name alone is not accepted as proof of a working shape key. It does not modify the input file.

A structurally valid file can be staged as the local `assets/LUNA.glb` (keep the original VRM and export separately as a backup), then run:

```powershell
npm run prepare:model
npm run lab:motion
```

The first command rechecks the same runtime contract; the second opens the MotionEngine calibration lab on loopback. In the app, open **تجربة الحركة** to inspect each expression and the face-channel sliders. Keep the generated model local and ignored by Git; do not commit the binary model or any personal source project.

**Important:** the current VRM Avatar Maker recipe does not by itself supply proof of the full TalkingHead facial contract. If the validator reports missing or non-deforming shapes, they must be authored or properly derived on a duplicate of the Blender project. Do not fill the missing channels with neutral placeholders and do not label that export production-ready. Keep the original exported VRM, because plain GLB export may omit VRM-specific metadata.

## Model requirement

Use **تحميل شخصية** to replace the default with another local `.glb` file. It must be a compatible full-body human model with:

- A Mixamo-compatible humanoid skeleton and expected Armature root.
- The 52 ARKit facial blend shapes and 15 Oculus viseme blend shapes used by TalkingHead/MotionEngine.
- A compatible face mesh and complete upper-body/hand rig.

A generic VRM file or face-only GLB is not sufficient. The sample avatar `brunette.glb` is not included because its upstream terms are non-commercial. Supply a model that you own or have permission to use.

The selected replacement GLB is parsed locally through a Blob URL; it is not uploaded or persisted. Qt keeps its lightweight renderer visible until the default GLB and MotionEngine are fully ready, and continues polling model health so a failed user replacement returns to Qt instead of leaving a blank canvas. The pinned default LUNA model loads automatically on startup.

## Interactions

- **وجه / نصفي / كامل** switches the camera view.
- Drag in the 3D view to orbit; use the mouse wheel to zoom.
- **إعادة ضبط** returns to the upper-body camera view and restores eye contact.
- LUNA's local emotion result is mapped to the upstream MotionEngine Director answer contract.
- MotionEngine decides whether a face/head/hand action passes its catalog, confidence and cooldown rules.
- Existing VEIO viseme events are forwarded to TalkingHead's viseme morph targets.
- Natural blink timing and small gaze shifts from `LunaAvatarBehaviorEngine` are forwarded through the separate ARKit eye morph channels; active channels are reset cleanly when they return to neutral.
- The Qt painter fallback maps MotionEngine expression names such as `tender` and `pensive` to the fallback's supported expression vocabulary, while the 3D path keeps the original upstream answer names.

## Speech and language

The pinned TalkingHead v1.7.0 source includes English, German, Finnish, French and Lithuanian lip-sync modules. It does not include an Arabic phonemizer. VEIO can forward its local timed viseme values directly to the 15 Oculus blend shapes, but the current Arabic letter-based estimate is approximate; it is not phoneme-level Arabic alignment.

## Development

Requires Node.js 22 and npm:

```powershell
cd modules/avatar3d
npm install --no-audit --no-fund
npm run test:contract
npm run test:natural
npm run test:motion
npm run build
```

The build inlines the local scripts/styles into a single HTML page and uses a SHA-256 CSP allowlist. Vite's asset inlining keeps the AudioWorklet local, so Qt WebEngine can keep local-file URL access disabled. No CDN is used in the runtime page.

The Windows workflow runs the standalone GLB contract tests and the LUNA natural-motion bridge tests before preparing the prototype model, then runs the full MotionEngine suite and builds the offline page. A passing workflow on the latest commit is still required before merge.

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

## Conversational face and body behavior

VEIO uses the vendored MIT MotionEngine compositor and Director rather than a parallel face/gesture engine. The original `facs.json` AU recipes, per-avatar limits, avoid rules, cross-fades and short beat envelopes remain intact. `src/luna-facs-extras.json` adds a small set of LUNA-specific asymmetric expressions (left/right smirks and eyebrow raises, embarrassment, uncertainty and skeptical smiles); it is merged on top of the upstream catalog.

`src/luna-gesture-catalog.js` adds explanatory, presenting and restrained speech-emphasis combinations using existing MotionEngine pose names and bone overlays. The Director continues to own confidence thresholds, channel cooldowns and gesture interruption policy. TTS word timing supplies pace/energy/emphasis/pause cues; these are presentation cues derived from text and provider timing, not acoustic pitch or emotion measurements.

Screen gaze is opt-in at the application layer. The approved screen-aware caller passes a screen point to the Qt host, which maps it into the local TalkingHead view and calls `head.lookAt`. During that short focus interval, which includes TalkingHead's 750 ms lookAt ramp plus the requested hold duration, the procedural bridge releases eye-direction and head/body rotation channels, skips Director/procedural head gestures and head-nod speech emphasis, while blink, breathing and hand gestures continue. When the focus expires, LUNA resumes its natural gaze and head motion. Disabling/offline cancels the queued TalkingHead `lookat` animation and releases its concrete eye/head morph channels. The reset-view control no longer injects a separate TalkingHead eye-contact animation.

### Procedural human-motion bridge

The renderer-neutral `LunaAvatarBehaviorEngine` is now connected to the TalkingHead humanoid rig through `src/human-motion-bridge.js`. Each Qt bridge frame can drive:

- Head pitch, yaw and roll, converted from the behavior engine's bounded degree values to TalkingHead's radian rotation channels.
- Subtle torso lean and shoulder sway through `bodyRotateX/Y/Z`.
- Low-amplitude chest breathing through TalkingHead's built-in custom `chestInhale` channel, following the behavior engine's breathing phase instead of running a second breathing clock. This is a rig-driven channel, not a GLB facial morph: TalkingHead scales `Spine1` and counter-scales `Neck`, `LeftArm` and `RightArm`; the final GLB contract explicitly requires those four bones and reports the exact missing breathing-support bone(s) before model approval.
- Discrete behavior gestures by name. Supported Python gestures are mapped into real `MotionEngine.Body` head/hand catalog entries; unknown animation names are deliberately ignored rather than approximated with a wrong movement.

The bridge sends targets to TalkingHead's system animation layer with a short interpolation. When MotionEngine is already playing a head/torso gesture, the procedural rotation override is released for that channel and resumes after the gesture ends. MotionEngine Director decisions take priority over a behavior-frame gesture on the same channel, and an occupied channel is never interrupted. Missing rig channels and non-finite values are handled safely.

#### Single-owner blink, gaze and breathing

`LunaAvatarBehaviorEngine` is the only ambient-motion clock for the 3D renderer. `src/natural-motion-ownership.js` removes TalkingHead's competing `breathing`, `head`, `eyes` and `blink` animation tracks from every mood, and removes their eye baselines before the avatar starts. The remaining pose, mouth and miscellaneous facial tracks stay available to TalkingHead/MotionEngine.

- Blinks are irregular, short and state-aware, with occasional double blinks; their active ARKit values are sent raw so a facial smoothing layer cannot flatten the fast blink.
- Gaze uses bounded saccades and eases back toward the conversation camera. Explicit screen focus temporarily owns gaze/head direction, not blinking or breathing.
- Breathing uses a 3.6–5.0 second state-aware cycle with a quicker inhale, short top hold and longer exhale. Its period eases when the conversation state changes; continuous speech slightly reduces chest excursion, while pauses allow a fuller breath.
- Small head turns, tilts, settling motions and shoulder sway are layered underneath approved MotionEngine gestures. The procedural head/torso channels are released while a discrete head gesture is active, then resume without cutting off the gesture.
- Disabling motion publishes an `enabled: false` frame immediately. The 3D bridge clears eye/head/chest overrides, resets face beats, stops active body gestures and cancels any pending screen-focus animation; returning online begins a fresh blink/gaze cycle instead of resuming a half-finished blink. The Qt fallback remains on one lightweight `AvatarMotion` controller (never double-driven by the 3D rig), but now shares the same asymmetric respiration curve and state-aware blink intervals as the 3D behavior engine. It eases its breath period across ready/listening/thinking/speaking/error/offline states, resets blink timing when motion is disabled or offline, and starts a fresh blink delay when re-enabled.

Run the focused JS bridge tests without downloading the GLB:

```powershell
npm run test:natural
```

The unit tests verify animation ownership across moods, blink/gaze release, screen-focus priority, disabled/offline cleanup, and the procedural motion channel contract. Visual approval of blink closure, chest amplitude and natural timing is still a separate Windows check on the approved LUNA model.

Two additional head gestures, `look_around` and `perk_up`, are available to both the interaction preview and behavior bridge. The tests in `src/human-motion-bridge.test.js` cover range conversion, missing channels, controller priority, channel release/resume, gesture catalog consistency and unsupported clips.

This completes the renderer bridge for natural conversational movement, not full locomotion. The current TalkingHead GLB does not provide a verified walk/run/root-motion clip set, so the avatar is not claimed to walk through the scene. Final proportions, chest movement, posture and gesture timing still require visual acceptance on the approved LUNA GLB and target Windows machine.

## Additional VRoid preparation path

The optional [VRoid-to-VEIO guide](tools/blender/vroid/README.md) and its Blender scripts are sourced from **TalkingHead v1.8.2 (MIT)**. They provide a practical path for converting a user-owned VRoid Studio character into a TalkingHead-style humanoid GLB: bone-name normalization, eye-look shape-key baking, and Oculus viseme/ARKit shape-key generation. The accompanying TalkingHead Blender add-on is included separately under `tools/blender/talkinghead-addon.py`.

This is **not** a runtime upgrade. VEIO remains pinned to TalkingHead v1.7.0 and Three.js 0.180.0 until a complete compatibility review and passing build/test run are available. In particular, do not apply Meshopt compression from the upstream v1.8.2 guide to the current VEIO model: the pinned v1.7.0 runtime does not register the v1.8.2 Meshopt decoder.

The upstream VRoid shape-key builder itself marks these mappings as unfinished: `jawForward`, `jawLeft`, `jawRight`, `jawOpen`, `mouthShrugLower`, `mouthShrugUpper`, `mouthUpperUpLeft`, `mouthUpperUpRight`, `cheekPuff`, `cheekSquintLeft/Right`, `noseSneerLeft/Right`, and `tongueOut`. Some can therefore be emitted as neutral placeholders. The builder creates the 15 Oculus viseme names, but their actual deformation still depends on the source VRoid mouth keys and needs visual calibration. No claim of a complete 52-shape, production-ready face is made by this toolchain.

The scripts run only inside Blender's Python environment, not VEIO's Python process. Keep a backup of the original `.blend` project: the upstream shape-key builder has `OVERRIDE = True` and can remove/rebuild existing keys with matching names.

The bundled TalkingHead Blender add-on also contains an adapted helper from `przemir/ApplyModifierForObjectWithShapeKeys` (MIT). Its separate full copyright and permission notice is preserved in `THIRD_PARTY_LICENSES/ApplyModifierForObjectWithShapeKeys-MIT.txt` and listed in `vendor/UPSTREAM_MANIFEST.json`.


## Optional virtual hand props (prototype)

`src/virtual-props.js` builds four small local Three.js objects at runtime: a phone, tablet, handled cup, and stylus. No object-model files, CDN content or external prop library are downloaded. The active object is parented to the selected Mixamo `LeftHand` or `RightHand` bone.

The controller reuses TalkingHead v1.7.0's built-in `playGesture('ok')` and CCD `ikSolve()` chain for a first-pass holding pose. This is not yet a production hand-grip solver: wrist offsets, prop rotation, finger curl, object scale and arm reach need visual calibration against the approved LUNA rig. The current prototype supports one prop in one hand at a time and only in the TalkingHead renderer; the VRM and Qt fallback renderers are not adapted yet.

The feature is off by default. Turn on **السماح لـ LUNA بإمساك هاتف أو تابلت أو كوب أو قلم افتراضي** in VEIO settings before the agent tools are exposed. Then request a prop explicitly; the agent asks for confirmation before displaying or removing it. Turning the setting off clears the current prop.

Each request creates its small geometries/materials lazily; replacing or clearing a prop removes the object and disposes its per-prop GPU resources. The avatar rig and IK solver remain owned by TalkingHead.

Test from `modules/avatar3d`:

```powershell
npm test -- --run src/virtual-props.test.js
```

A passing unit test only verifies procedural geometry, bone attachment, selector validation, the IK call contract and cleanup. It does not establish that the hand actually closes around the object on the final character. Visual Windows acceptance remains required.

## Interactive expression and gesture preview

The avatar view includes **تجربة الحركة**. Once a compatible GLB is loaded, the panel builds its selectors from the actual MotionEngine catalogs:
- Face expressions are read from the active FACS expression catalog.
- Head gestures and hand gestures are read from the active body gesture catalog.
- The user can preview a facial expression, a head movement, a hand gesture, or all three together.
- One-hand gestures can be mirrored to the other hand using MotionEngine's existing mirror support.
- The reset action stops both body channels, clears transient facial beats, and returns the face to the neutral mood.

The preview bridge is in `src/motion-preview.js`, with tests in `src/motion-preview.test.js`. The Qt/WebEngine bridge exposes `getMotionPreviewCatalog()`, `previewMotion(request)`, and `resetMotionPreview()` on `window.VEIOAvatar`.

This panel is a visual calibration aid, not a second animation engine. It does not use a cloud classifier or send text to a provider. It refuses manual preview while LUNA is speaking to avoid fighting with live lip-sync and conversational motion. Catalog options refresh when a model is loaded or replaced. The panel is not proof of final visual quality; each expression and gesture still needs acceptance on the approved LUNA model and target Windows device.

No new runtime dependency, model, or Three.js version was added.

## Interactive prop-grip calibration

The avatar view now includes **ضبط القبضة**. It lets the user choose phone/tablet/cup/stylus and left/right hand, then adjust:
- The prop's local position relative to the palm (X/Y/Z, metres).
- The prop's local rotation (X/Y/Z, degrees in the UI; radians in the stored profile).
- The shoulder-relative IK target (X/Y/Z, metres).

Calibration is a versioned local profile in `src/virtual-prop-calibration.js`. Each of the four props has an independent profile for each hand. Values are bounded before they reach the runtime: palm offsets ±0.25m, Euler rotations ±π, and IK target offsets ±0.75m. Invalid vectors fall back to safe defaults. Updating an active prop reapplies its transform and IK target; if IK rejects the change, the previous profile and transform are restored.

When the Qt WebEngine profile allows local storage, profiles persist under `veio.luna.virtual-prop-calibration.v1` in that local browser profile. This data never leaves the device. If file-origin storage is unavailable, calibration still works for the current session and the UI reports that it could not persist.

The JavaScript bridge exposes `getVirtualPropCalibration()`, `setVirtualPropCalibration(profile)`, and `resetVirtualPropCalibration()` through `window.VEIOAvatar`. The settings are calibration controls, not proof of a correct grip: final finger curl, wrist orientation, object collision/occlusion and arm reach still require visual acceptance on the approved LUNA GLB. No new dependency or Three.js upgrade was added.




## تفاعل LUNA وإضافاتها المرئية

- عقد الإيماءات `luna_avatar_interaction_contract.py` يعرض فقط الأسماء المتوافقة مع العارض النشط: Qt يحتفظ بحركاته، TalkingHead يطابق مفاتيح `FRAME_GESTURES` الـ18 مع محرك MotionEngine، وVRM لا يعلن إيماءات يدوية لأن عارضه الحالي يتلقى ردود الفعل السياقية فقط. لا يُعرض `jump` أو `dance` على TalkingHead لأنهما غير موجودين في خريطة 3D الحالية.
- ستة أشياء إجرائية خفيفة: `phone`, `tablet`, `cup`, `stylus`, `laser`, `card`. لكل شيء معايرة مستقلة لليد اليمنى واليسرى، ويمكن نقله لليد المقابلة أو تركه.
- تظهر هذه الوظائف عبر واجهة TalkingHead المحلية فقط. لا تدّعي واجهة VRM أو Qt ثنائية الأبعاد أنها تدعم إمساك مجسم 3D.
- الأوامر التي تغيّر الغرض تمر من إعداد **الأشياء الافتراضية** ومن موافقة مركزية `app_control` لمرة واحدة. الإيماءات فقط تغيير عرضي في الشخصية ولا تمنح أي وصول إلى الجهاز.
- يمكن عرض لوحات إشعار محلية محدودة بجانب الشخصية. الحد الأقصى ثلاثة، والنص محدود، ولكل لوحة مدة صلاحية، ولا يوجد إرسال شبكي.
- طلبات Python من العامل الخلفي تمر بإشارة Qt إلى خيط WebEngine الرئيسي؛ لا تستدعي الواجهة `runJavaScript` مباشرة من خيط الوكيل.
- لا تزال مواضع القبضة والـIK تحتاج معايرة بصرية على موديل LUNA النهائي؛ نجاح ربط الأوامر لا يعني اعتماد شكل الأصابع أو الرسغ.


### توافق الإيماءات بين العارضات

| العارض | الإيماءات اليدوية من المحادثة | الحدود |
|---|---|---|
| Qt | كتالوج Qt الكامل (ومن ضمنه jump وdance) | حركات الرسم الخفيف فقط؛ لا توجد مجسمات يد ثلاثية الأبعاد |
| TalkingHead | 18 إيماءة معرفة في `FRAME_GESTURES` | يتطلب نموذج GLB جاهزًا؛ أي اسم غير موجود في خريطة MotionEngine لا يظهر كخيار |
| VRM | 4 إيماءات آمنة: wave وnod وthink وtilt | تُحوّل إلى greeting/acknowledge/thinking/curious clips الموجودة؛ لا نعلن بقية الحركات ما لم يوجد clip حقيقي |

اختبار `tests/test_luna_avatar_interaction_contract.py` يقارن قائمة Python مباشرةً بمفاتيح خريطة JavaScript حتى لا تنفصل القدرات المعروضة عن الحركات التي ينفذها 3D.


- أداة المحادثة `luna_avatar_capabilities` تقرأ العارض النشط والإيماءات التي يدعمها، حالة تمكين الأشياء الافتراضية، جاهزية TalkingHead، وحالة الغرض الممسوك. هي قراءة محلية فقط ولا تبدأ اتصالًا أو تفعيلًا.

## Competitor-informed presentation controls

The avatar can consume an optional structured presentation cue from the assistant:

- `[EMOTION:happy]`, `[GESTUREINTENT:greeting]`, `[SOCIALTONE:bright]`
- `[RELATIONSHIPSTAGE:trusted]`, `[GAZETARGET:user]`, `[DURATIONHINT:short]`
- `[ACTION:wave]` and the other allowlisted presentation actions.

The parser removes supported control tags before a reply is stored, displayed or spoken. It preserves tags inside inline/fenced code. These cues only affect presentation; they are not tool instructions, permission grants, or evidence that a task succeeded. A model-authored `TASKSTATE` or `APPROVALSTATE` is ignored.

Verified task states arrive through VEIO's trusted ToolAgent/ComputerAgent lifecycle and are displayed separately from the avatar's listening/thinking/speaking state. A task is shown as completed only after the trusted runtime reports a completion state; inconclusive checks remain uncertain.

The HUD offers local scene presets (Frost, Studio, Warm, Transparent). They use CSS-only local styling, persist locally when storage is available, and add no image, model, network or 3D rendering dependency.

Pure presentation-contract tests:
```powershell
pytest -q tests/test_luna_avatar_presentation.py
``

Stage preset tests run through the existing avatar Vitest suite:
```powershell
npm run test:motion
``

These tests are authored but have not yet been executed on a valid GitHub runner; do not interpret their presence as a passing CI result.

## Local VRM character library

Imported VRM 0.x/1.0 models are validated before being stored in VEIO's local avatar library. The library is keyed by the SHA-256 digest of each model, so importing the same file twice does not create duplicates. Selecting a library entry copies it atomically into the active-model slot and restores it through the existing three-vrm renderer. The context menu shows the local model title, author and license metadata; inactive entries can be removed only after a confirmation. The active entry cannot be removed until another model is selected.

The library stores the local VRM binaries under `lok_data/avatar_models/library/` and keeps the active compatibility file as `luna_avatar.vrm`. It does not upload models or download external assets. The 100 MB per-model validation limit and self-contained-resource requirement remain in force.

Library safety tests:

```powershell
pytest -q tests/test_luna_vrm_renderer.py
```

