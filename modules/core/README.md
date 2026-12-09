# Core application modules

This directory contains the desktop application's shared Python modules. It is intentionally kept as a **flat import directory** for now: the maintained entry point, tests, and PyInstaller spec add `modules/core` to the module search path, and modules import one another by their existing top-level names (for example, `from lok_capabilities import ...`). Moving files into nested packages requires a coordinated import migration and packaging tests; do not move files based on filenames alone.

## Module groups

- **Runtime and orchestration:** `lok_core.py`, `loky_foundation.py`, `loky_hub.py`, `loky_hybrid_runtime.py`, `loky_unified.py`, `loky_unified_architecture.py`.
- **Agents and reasoning:** `loky_agent_loop.py`, `loky_legacy_agent_loop.py`, `loky_agents.py`, `loky_cognition.py`, `loky_context.py`, `loky_persona.py`, `loky_friend.py`, `loky_eval.py`.
- **Capabilities and device integration:** `lok_capabilities.py`, `lok_partial_features.py`, `computer_control.py`, `loky_computer_agent.py`, `loky_pc_remote.py`, `loky_link.py`, `loky_group1.py` through `loky_group4.py`.
- **Memory and adaptation:** `loky_daily_memory.py`, `loky_dialog_memory.py`, `loky_memory_plus.py`, `loky_social_engine.py`.
- **Models, providers, and web:** `lok_model_router.py`, `loky_providers.py`, `lok_web.py`, `loky_v5_auto_router.py`, `loky_v5_capabilities.py`, `loky_system_registry.py`.
- **Desktop presentation and interaction:** `lok_visual_avatar.py` (Qt fallback renderer and behavior bridge), `luna_avatar_behavior.py` (renderer-independent natural motion, VRM/ARKit expressions, gaze and visemes), `luna_avatar_display.py` (unified Qt/3D avatar surface), `luna_vrm_renderer.py` (local VRM model validation, storage and WebEngine host), `lok_avatars.py`, `lok_brand.py`, `loky_speech.py`, `loky_notify.py`.
- **Documents, diagnostics, and evaluation support:** `loky_document_tools.py`, `lok_capabilities.py` (DocumentReader, SQLite/FTS5 local knowledge index, backups and process inventory), `luna_system_diagnostics.py` (read-only hardware/network status), `luna_docling.py` (strictly offline opt-in PDF layout/table extraction), `luna_data_analysis.py` (bounded local CSV profiles), `luna_windows_sandbox.py` (sanitized manual Windows Sandbox workspaces), `loky_extras.py`, `loky_chat_audit.py`, `loky_error_log.py`, `loky_finetuning.py`, `loky_quality_lab.py`, `lok_feature_catalog.py`.

These labels describe the main responsibility, not exclusive dependencies. Some modules bridge multiple groups.

## Import and runtime contracts

- The root `main.py` adds `modules/core`, `modules/study`, `modules/learning`, and `modules/ui` to `sys.path` before importing application modules.
- `pytest.ini` and `LUNA.spec` maintain corresponding module search paths. Update all three locations, plus affected tests, whenever a module is moved or renamed.
- Several core modules import modules from other source groups (notably the study export helpers). Keep the existing search-path setup unless imports are migrated as one tested change.
- Runtime files and user data belong under the project directory supplied to each service, not beside the source module. In particular, memory, settings, logs, and study data must not start writing under `modules/core`.
- The codebase is **not entirely framework-independent**. Most services are plain Python, while desktop-facing pieces use Qt and other integrations load platform-specific or optional libraries conditionally.
- Optional integrations (for example, image, document, speech, computer-control, and fine-tuning libraries) should remain optional where the code already guards their imports. Do not add them to unconditional imports without checking installation and startup behavior.

## Safe maintenance checklist

1. Search all imports and dynamic module-loading references before moving or removing a module.
2. Inspect the relevant tests and the root entry point.
3. Update `main.py`, `pytest.ini`, and `LUNA.spec` together when the import path changes.
4. Preserve project-root data paths and the independent `LOK/` application.
5. Run the relevant tests and a PyInstaller build in a suitable Windows environment before declaring a runtime or packaging change verified.

The legacy `LOK/` application has its own source tree and remains separate from these maintained root-application modules.


## Local knowledge search and device diagnostics

- `LocalKnowledgeBase` stores approved text documents in `knowledge_index.sqlite3`; it uses SQLite FTS5 when the SQLite build provides it and a bounded keyword fallback otherwise.
- Existing `knowledge_index.json` is treated as a one-time migration source and is deliberately not deleted. The SQLite database and its WAL/SHM sidecars are private local state and are ignored by Git.
- The indexer skips environment files, tokens, credentials, memory/chat/profile/reminder stores, symlinks, and common build/vendor directories.
- `luna_system_diagnostics.py` reports local utilization and network-interface counters without collecting IP/MAC addresses. Its Internet check uses a fixed TCP probe and is exposed only behind the central network approval gate.

- `luna_docling.py` is a separate opt-in PDF backend. It requires a pre-fetched artifact directory and Hugging Face offline flags; remote Docling services remain disabled. The default PDF path stays pypdf/Tesseract.

- `luna_data_analysis.py` reads explicit CSV paths only from the project or standard user data folders after the central `privacy_read` approval. It returns bounded aggregate statistics without source rows or category values.

- `modules/foundation/outbound_guard.py` is a separate foundation-layer safeguard used by `loky_agent_loop.py`. It blocks common credential patterns in network/browser tool arguments before confirmation; it is heuristic rather than a complete DLP engine.
- `luna_windows_sandbox.py` only prepares a clean source snapshot and a hardened `.wsb` config. VEIO never launches the sandbox or runs commands.


## Unified LUNA avatar renderers

`luna_avatar_display.py` is the stable UI entry point. It shares one `VisualAvatar` behavior controller across three presentation modes:

- `luna_avatar_host.py` hosts the default offline TalkingHead GLB renderer.
- `luna_vrm_renderer.py` loads and stores a user-selected local VRM as an alternate model.
- `lok_visual_avatar.py` keeps the low-resource Qt painter available when WebEngine or WebGL cannot run.

`luna_avatar_behavior.py` produces the renderer-neutral FACS/ARKit/Oculus frame; `luna_avatar_director.py` maps VEIO's local emotion result to MotionEngine's answer contract and translates cues for the Qt fallback. Switching a renderer does not create a second behavior engine.

## LUNA desktop companion

`luna_avatar_companion.py` keeps the same `LunaAvatarDisplay` widget alive when the user closes the main VEIO workspace:

- Main-window **X / Alt+F4** hides the workspace and moves the existing avatar widget into a transparent, frameless, draggable desktop window with `WindowStaysOnTopHint`.
- A Windows system-tray icon provides **Open VEIO**, **Show LUNA**, **Hide LUNA**, **Always on top**, and **Exit VEIO** actions.
- The floating surface has direct controls to reopen VEIO, hide to tray, or exit completely; a context menu provides the same actions.
- `QApplication.setQuitOnLastWindowClosed(False)` keeps the event loop alive while the workspace is hidden. The normal `aboutToQuit` shutdown hooks still run when the user chooses Exit.
- If a system tray is unavailable, the hide button is disabled and the floating window retains visible Open and Exit controls, so the user cannot lose the application.
- The avatar widget is reparented between layouts; no second Three.js WebEngine or VRM model is created.
- The first position defaults to the bottom-right of the cursor's screen; after that, the last position is saved and restored when it still intersects an available display. Restored coordinates are clamped to the current work area, so removing a monitor does not strand LUNA off-screen.
- After a drag, LUNA snaps to a nearby screen edge when the dropped position is close enough.
- The floating header has **A− / A+** avatar-size controls (65–150%), a quick opacity cycle and a compact toggle. Context menus provide size presets (75/100/125/150%) and window-opacity presets (45/60/75/88/100%). The compact state is independent from the stored expanded size.
- The **While fullscreen** preference is off by default; users may keep LUNA visible, hide it while a different app covers the whole monitor, or compact it. Fullscreen detection is a read-only Win32 foreground-window bounds check; it does not capture screen pixels, titles or app contents. A manual hide is never auto-undone.
- The existing wake-word handler can summon the same floating LUNA again without opening the main workspace. The tray and context menu still provide a manual restore.
- Position, expanded scale, opacity, compact mode, fullscreen preference and Always-on-top are saved through the existing private `lok_data/partial_features.json` state. Geometry writes are debounced to avoid saving on every mouse-move event.
- `Ctrl+Shift+L` or the main menu action opens the floating companion while the main window remains open.

## LUNA's eight avatar upgrades

- **Face:** the upstream FACS catalog is extended with asymmetric smirks, one-sided brow beats, embarrassment and uncertainty. The Qt painter also draws asymmetric mouth corners and asymmetric brow movement.
- **Gaze:** conversation eye-contact and saccades remain state-aware. During an approved screen-understanding/reading request, LUNA can look toward the current pointer position; cloud screen reading keeps the existing screen-view permission gate, and private mode/emergency stop disables it.
- **Body language:** MotionEngine's existing head/hands channels and pose catalog are reused for open palms, shrug, facepalm, hand-on-heart, pointing, explanation, presenting and short emphasis gestures. The Qt fallback has matching lightweight poses for core actions.
- **Voice rhythm:** timed word boundaries and punctuation supply conservative pace/pause/emphasis cues for torso and occasional hand/head beats. These are not acoustic pitch/loudness measurements.
- **Waiting posture:** a small secondary-motion layer shifts hips, spine and shoulders and modulates breathing. It yields to authored gestures and higher-priority states.
- **Appearance:** the 3D renderer supports two local whole-GLB profiles (Daily/Formal). It does not yet support interchangeable hair/clothing meshes; those require separately licensed and rig-compatible assets.
- **Props:** mug, phone and keyboard primitives attach to the existing humanoid hand/hips bones and trigger a corresponding pose.
- **Desktop:** compact mode, edge snap, persisted fullscreen preference (off/hide/compact) and wake-word summon extend the original floating companion.

## Conversational motion and Arabic lip sync

- `luna_avatar_behavior.py` ages per-action cooldowns using animation time, prevents the same gesture from repeating too quickly, and avoids interrupting an active body gesture unless a caller explicitly forces it.
- Blink timing, double-blink probability and gaze range vary with **listening**, **thinking** and **speaking** states. Idle micro-movements remain separate from deliberate conversational reactions.
- The shared MIT MotionEngine FACS moods (including tender, wistful, skeptical, amused, shy, pensive and confused) are passed through to the Qt fallback rather than flattened to generic happy/sad states. Brief one-brow beats alternate sides between decisions; playful text can use the existing left/right smirk recipes.
- The 3D renderer already schedules emphasis gestures through MotionEngine/LunaIdleMotion. The Qt fallback now reuses its existing `nod` and `soft_emphasis` clips on strong word-emphasis peaks, with an independent cooldown; it does not run this second path while a 3D renderer is active.
- `luna_avatar_director.py` adds lightweight local text cues for questions, confusion, laughter, affection and goodbyes, on top of the existing greeting, thanks, apology and congratulation cues. These cues only drive presentation; they do not change model decisions or permissions.
- Edge TTS word-boundary offsets and durations remain the source of word-level timing. Within each word, VEIO estimates mouth-shape classes from Arabic/Latin graphemes (including common consonant groups, short-vowel marks and shadda); older sentence-boundary-only streams are split across visible words as a coarse fallback.
- The within-word sequence is still an articulation-based estimate, not Arabic phoneme-level forced alignment. No extra speech model or cloud classifier is added; the current implementation reuses the TTS timing stream and local behavior engine.
