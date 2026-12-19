# Core application modules

This directory uses a **hybrid import layout**, not a wholly flat package. Legacy top-level modules remain in `modules/core/` because `main.py`, tests, and compatibility imports still resolve names such as `lok_capabilities`. Newer and extracted code also lives in canonical namespace packages such as `agents/`, `core_foundation/`, `features/`, `integrations/`, `memory/`, `providers/`, `safety/`, and `ui_support/`.

The source tree uses PEP 420 namespace-package behavior for `modules/` and `modules/core/`. Keep both import styles working while migrating: do not move a compatibility module based on its filename alone. The root entry point adds the legacy module search paths, while the PyInstaller configuration discovers dynamic `modules.*` imports and their namespace ancestors.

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
- `pytest.ini` and `VEIO.spec` maintain corresponding module search paths. Update all three locations, plus affected tests, whenever a module is moved or renamed.
- Several core modules import modules from other source groups (notably the study export helpers). Keep the existing search-path setup unless imports are migrated as one tested change.
- Runtime files and user data belong under the project directory supplied to each service, not beside the source module. In particular, memory, settings, logs, and study data must not start writing under `modules/core`.
- The codebase is **not entirely framework-independent**. Most services are plain Python, while desktop-facing pieces use Qt and other integrations load platform-specific or optional libraries conditionally.
- Optional integrations (for example, image, document, speech, computer-control, and fine-tuning libraries) should remain optional where the code already guards their imports. Do not add them to unconditional imports without checking installation and startup behavior.

## Safe maintenance checklist

1. Search all imports and dynamic module-loading references before moving or removing a module.
2. Inspect the relevant tests and the root entry point.
3. Update `main.py`, `pytest.ini`, and `VEIO.spec` together when the import path changes.
4. Preserve project-root data paths; `LOK/` is not part of the current tracked root tree (pytest excludes any old local copy).
5. Run the relevant tests and a PyInstaller build in a suitable Windows environment before declaring a runtime or packaging change verified.

The current maintained desktop application is the root VEIO tree. A local legacy `LOK/` directory, if present from an older checkout, is excluded from the maintained pytest discovery scope.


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
- The initial floating position is at the bottom-right of the cursor's current screen. The user can drag it to any screen position; always-on-top is enabled by default and saved in user settings.
- `Ctrl+Shift+L` or the main menu action opens the floating companion while the main window remains open.

## LUNA conversational behavior — stage 1

The shared `LunaAvatarBehaviorEngine` remains the renderer-neutral behavior source. It supplies calibrated FACS/ARKit face values, Oculus visemes, state-aware blink timing, natural saccades, and a smooth normalized attention target.

The 3D path reuses the vendored MIT MotionEngine FACS compositor, gesture catalog and Director. `luna-expression-catalog.js` preserves its upstream AU mappings/limits and adds only eight LUNA-specific recipes: left/right smirk, left/right one-brow beat, embarrassed, uncertain and two skeptical half-smiles. The Qt painter receives the same FACS mood names instead of flattening them into generic happy/sad/concerned states.

`luna-gesture-catalog.js` adds three conversation-only combinations on top of the upstream calibrated poses: `explain`, `present`, and `soft_emphasis`. Timed speech prosody comes from the TTS word-boundary stream where available; local TTS falls back to a conservative text/duration estimate. The Qt fallback reuses its existing `nod` and `soft_emphasis` gestures on strong emphasis peaks, while the 3D Director owns its own per-channel cooldowns.

When an approved screen-understanding action requests a gaze cue, `look_at_screen_point` or `focus_screen_region` directs the shared behavior frame and TalkingHead's `lookAt` target. A generation token clears the target after the requested interval. The helper does not grant screen access: the caller must pass the existing emergency-stop, privacy-mode, capability and permission checks first.
