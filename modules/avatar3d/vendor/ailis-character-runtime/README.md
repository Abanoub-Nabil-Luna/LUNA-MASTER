# AILIS character-runtime components (selective upstream)

Source: https://github.com/haowenGuo/AILIS
Source branch: main
Pinned source commit: 361a733e1a613eec7e63d334b48ff18d8c23a6c1
Review date: 2026-12-11
Project code license: MIT; the complete upstream MIT notice is retained in LICENSE.

These files are copied from AILIS without modification:
- behavior-scheduler.js
- character-state-machine.js
- emotion-mixer.js
- persona-surface.js
- scene-director.js
- chatvrm-amica-screenplay.js (adapted architecture; see CHATVRM-AMICA-NOTICE)

They are isolated under this directory and are not yet the active renderer. VEIO-specific integration must be implemented in adapters outside this vendor directory. Do not modify these upstream copies; update the source pin and manifest when refreshing them.

The AILIS VRM binary is deliberately not copied: the checked repository license covers project code, but a separate license/redistribution grant for Resources/AILIS.vrm was not established. The current MIT-licensed Rocketbox-derived GLB remains the approved technical fallback until a replacement model has independently verified rights and passes VEIO's strict 52 ARKit + 15 Oculus deformation contract.

## VEIO runtime integration

`src/ailis-persona-adapter.js` connects normalized AILIS persona/task states, emotion mixes and scene moods to VEIO's existing MotionEngine/TalkingHead renderer. `src/main.js` routes compatible presentation payloads through this adapter, selects the strongest supported FACS mood (rather than pretending the renderer supports simultaneous FACS blending), maps supported gesture intents to existing MotionEngine gestures, and applies the scene mood to the stage background. Unsupported gestures are safely ignored. Arabic emotion hints use Unicode-aware letter boundaries. Focused tests are in `src/ailis-persona-adapter.test.js`.
