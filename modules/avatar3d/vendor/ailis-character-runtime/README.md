# AILIS character-runtime components (selective upstream)

Source: https://github.com/haowenGuo/AILIS
Source branch: main
Review date: 2026-12-11
Project code license: MIT; the complete upstream MIT notice is retained in LICENSE.

These files are copied from AILIS without modification:
- behavior-scheduler.js
- character-state-machine.js
- emotion-mixer.js
- persona-surface.js
- scene-director.js
- chatvrm-amica-screenplay.js

They are isolated under this directory and are not yet the active renderer. VEIO-specific integration must be implemented in adapters outside this vendor directory. Do not modify these upstream copies; update the source pin and manifest when refreshing them.

The AILIS VRM binary is deliberately not copied: the checked repository license covers project code, but a separate license/redistribution grant for Resources/AILIS.vrm was not established. The current MIT-licensed Rocketbox-derived GLB remains the approved technical fallback until a replacement model has independently verified rights and passes VEIO's strict 52 ARKit + 15 Oculus deformation contract.
