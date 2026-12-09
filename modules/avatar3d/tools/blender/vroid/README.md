# VRoid character preparation for VEIO

**Source:** [TalkingHead v1.8.2 — VRoid workflow](https://github.com/met4citizen/TalkingHead/blob/v1.8.2/blender/VRoid/VROID.md)  
**Code licenses:** TalkingHead v1.8.2 source files are MIT; the included Blender add-on also adapts `apply_modifiers` from `przemir/ApplyModifierForObjectWithShapeKeys` (MIT, Copyright (c) 2015 Przemysław Bągard). Its complete separate notice is preserved at `THIRD_PARTY_LICENSES/ApplyModifierForObjectWithShapeKeys-MIT.txt`.  
**Local runtime:** VEIO still uses TalkingHead v1.7.0 and Three.js 0.180.0. This guide adds authoring tools only; it does not upgrade the app's runtime.

This workflow can convert a character you created and are permitted to use in VRoid Studio into a GLB with a TalkingHead-compatible humanoid bone naming scheme, eye-look shape keys, and a set of Oculus viseme shape keys.

## What you need

- VRoid Studio, with a character you created or have rights to use.
- Blender 4.0 or later.
- The Blender **VRM format** importer extension.
- The bundled [TalkingHead Blender add-on](../talkinghead-addon.py).

This workflow is optional and is not needed to run VEIO. Blender and VRoid are authoring tools, not VEIO runtime dependencies.

## Safe conversion sequence

1. Export your character from VRoid Studio as **VRM 1.0**.
2. Open it in Blender using the VRM importer.
3. Save a **separate working copy** of the Blender project before running any scripts. Do not run the scripts on your only original file.
4. In the Outliner, delete the VRoid `Colliders` collection hierarchy; TalkingHead does not use those VRM spring-bone collider objects.
5. Run `rename-vroid-bones.py` from Blender's Scripting workspace. It converts VRoid's `J_Bip_*` bone names into the humanoid names used by TalkingHead and resets the root hierarchy.
6. Run `build-vroid-eyes.py` to bake the eye-look directions into shape keys. This script expects the armature and face objects to be named `Armature` and `Face`, and the eye bones to be named `LeftEye` and `RightEye`.
7. Run `build-vroid-shapekeys.py` to derive the other available ARKit-style face controls and the 15 Oculus viseme names from VRoid's `Fcl_*` face keys.
8. Select the armature and use the TalkingHead add-on's **Operations → Fix bone axes (T-pose)**. Use **Scale character** only when needed.
9. Set material Metallic values to 0, apply object transforms, and export **glTF Binary (.glb)**. Keep the model reasonably light in polygon count and texture size for VEIO's integrated-graphics target.

## Important limitations — read before using the result

The source's own v1.8.2 guide says some ARKit shape keys are not implemented yet. In the supplied shape-key builder these mappings are explicitly TODO: `jawForward`, `jawLeft`, `jawRight`, `jawOpen`, `mouthShrugLower`, `mouthShrugUpper`, `mouthUpperUpLeft`, `mouthUpperUpRight`, `cheekPuff`, `cheekSquintLeft`, `cheekSquintRight`, `noseSneerLeft`, `noseSneerRight`, and `tongueOut`. Where no source morph is available, the script can create a neutral placeholder rather than a real facial deformation.

The builder defines these 15 viseme names: `viseme_sil`, `viseme_aa`, `viseme_E`, `viseme_I`, `viseme_O`, `viseme_U`, `viseme_PP`, `viseme_FF`, `viseme_TH`, `viseme_DD`, `viseme_kk`, `viseme_CH`, `viseme_SS`, `viseme_nn`, and `viseme_RR`. Their actual mouth movement depends on the underlying VRoid `Fcl_MTH_*` keys, so inspect the result in the MotionEngine calibration lab. Do **not** assume that the presence of a shape-key name means that the deformation is complete or calibrated.

**Destructive-operation warning:** both eye and face builders overwrite existing shape keys by default: `build-vroid-eyes.py` sets `OVERRIDE_EXISTING = True`, and `build-vroid-shapekeys.py` sets `OVERRIDE = True`. Matching keys are removed and rebuilt. Always run both scripts on the duplicate project saved in step 3.

This toolchain creates mouth shapes; it does not provide Arabic phoneme recognition, forced alignment, or phoneme-level Arabic lip-sync. Those are separate runtime tasks.

## VEIO compatibility note

The app currently vendors TalkingHead v1.7.0 / Three.js 0.180.0. The upstream v1.8.2 guide mentions Meshopt compression, but VEIO's pinned v1.7.0 loader does not register the v1.8.2 Meshopt decoder. Export a normal uncompressed GLB for now; do **not** apply Meshopt compression until the runtime is upgraded and validated.

After export, validate the skeleton, all face morphs and each viseme in `modules/avatar3d/vendor/motion-engine/lab/`. Only a model that passes those checks should be considered as a LUNA production candidate.

## Upstream files in this folder

The three Python scripts are copied byte-for-byte from TalkingHead v1.8.2:

- `rename-vroid-bones.py`
- `build-vroid-eyes.py`
- `build-vroid-shapekeys.py`

The matching `talkinghead-addon.py` is copied from the same release's `blender/MPFB/` folder. Source hashes and the release commit are recorded in `modules/avatar3d/vendor/UPSTREAM_MANIFEST.json`. The existing vendored TalkingHead MIT license is reused for TalkingHead code. The add-on's separately adapted modifier helper retains its own full MIT notice in `THIRD_PARTY_LICENSES/ApplyModifierForObjectWithShapeKeys-MIT.txt`. The scripts are not new runtime dependencies.
