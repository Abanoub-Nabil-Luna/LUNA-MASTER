# LUNA model source for MotionEngine calibration

The default model is prepared at:

modules/avatar3d/assets/LUNA.glb

Run npm run prepare:model from modules/avatar3d (or simply run npm run lab:motion).
The same file is used by the desktop renderer and this calibration lab; Vite
serves the shared assets directory at the lab root, so stage.js loads ./LUNA.glb.

The pinned base asset is Microsoft Rocketbox Female_Adult_07, converted to GLB
and distributed under MIT. The preparation script verifies the upstream Git
blob SHA, renames the root and eye nodes required by TalkingHead, and checks for
all 52 ARKit morph targets, all 15 Oculus visemes, and the expected humanoid bones.

You may place another compatible GLB in modules/avatar3d/assets/ and select it
with ?avatar=./other-model.glb. Keep models below 10 MiB for the default offline
inline bundle; the desktop build does not fetch models at runtime.

See assets/LUNA_MODEL_PROVENANCE.md and
assets/MICROSOFT_ROCKETBOX_LICENSE.md for provenance and licensing.
