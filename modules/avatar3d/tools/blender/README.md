# Blender preparation tools copied from TalkingHead v1.7.0

These are the original upstream Blender Python scripts, copied without rewriting their geometry operations:

- `rename-mixamo-bones.py` — normalize Mixamo bone names to the humanoid naming expected by TalkingHead.
- `rename-avatarsdk-shapekeys.py` — rename Avatar SDK/MetaPerson facial shape keys.
- `rename-cc4-shapekeys.py` — rename Character Creator 4 facial shape keys.
- `rename-rocketbox-shapekeys.py` — rename Microsoft Rocketbox facial shape keys.
- `rename-tomcat-shapekeys.py` — rename Tomcat facial shape keys.
- `build-extras-from-arkit.py` — derive TalkingHead extra controls (mouthOpen, mouthSmile, eyesClosed, eyesLookUp, eyesLookDown) from ARKit blendshapes.
- `build-visemes-from-arkit.py` — experimental Oculus viseme derivation from ARKit shape keys.

## How to use

1. Open a **copy** of your own licensed Blender project; never run a batch shape-key operation on your only source file.
2. Confirm that the model has a Mixamo-compatible armature and the 52 ARKit facial shape keys before deriving extra controls.
3. Run only the matching rename script for the model source.
4. Run `build-extras-from-arkit.py` when the extra TalkingHead controls are missing.
5. Run `build-visemes-from-arkit.py` only on a copy. The upstream source labels this script experimental; inspect every generated mouth shape and adjust the weights for LUNA's face.
6. Export GLB and validate the facial morph target names/values in the MotionEngine calibration lab.

These scripts require Blender's embedded Python and the `bpy` module. They do not run in VEIO's normal Python process. They are tooling for preparing a model, not runtime dependencies.

## Upstream and license

Source: https://github.com/met4citizen/TalkingHead/tree/v1.7.0/blender

The scripts are covered by the vendored TalkingHead MIT license at `modules/avatar3d/vendor/talkinghead/LICENSE`. Their upstream file SHA values are recorded in `modules/avatar3d/vendor/UPSTREAM_MANIFEST.json`.

No sample Ready Player Me model or Mixamo animation file is included. The example Ready Player Me avatar is CC BY-NC 4.0 and is not suitable for use in a commercial VEIO release; Mixamo raw animation files also have distribution restrictions stated in the upstream README.

## Rocketbox conversion pipeline

convert-rocketbox.py is the MIT-licensed conversion pipeline adapted from
927tanmay/react-ai-voice-avatar. It imports a Rocketbox *_facial.fbx, normalizes
the Biped skeleton to TalkingHead names (including Armature, LeftEye, and
RightEye), retains the 52 ARKit shapes and 15 Oculus visemes, drops unused
morphs, relaxes the arm/hand rest pose, downsizes textures, and exports a GLB.

Example command (run in Blender's bundled Python environment):

    blender --background --python modules/avatar3d/tools/blender/convert-rocketbox.py -- --input path/to/Female_Adult_07_facial.fbx --output modules/avatar3d/assets/LUNA.glb --texture-size 1024

Keep the source avatar's sibling Textures folder beside the FBX. The script
fails early if the required TalkingHead bones, ARKit shapes, or Oculus visemes
are missing. MIT notices for the tool and source avatar are kept beside the
script and model.

## VRoid / VRM model preparation (TalkingHead v1.8.2 tools)

A second, optional preparation path is available under `vroid/` for a character authored in VRoid Studio and exported as VRM 1.0. The original bone-renaming, eye-shape and ARKit/Oculus shape-key scripts are copied byte-for-byte from TalkingHead v1.8.2; the matching TalkingHead Blender add-on is included at `talkinghead-addon.py` with a VEIO safety adaptation: its Apply modifiers operator works on an isolated object copy, reports failure instead of claiming success, removes temporary objects, and commits the converted mesh only after success.

See [vroid/README.md](vroid/README.md) for the conversion sequence, required Blender/VRM setup, destructive-operation warning, and the known incomplete shape-key mappings. This is an authoring toolchain only: it does not add Python, Blender, VRoid, or C++ dependencies to VEIO's runtime.

**Important:** the upstream v1.8.2 guide explicitly marks several ARKit mappings as TODO. The generated file may contain empty placeholder shape keys; it must not be described as a fully calibrated 52-shape model until checked in the MotionEngine calibration lab. Run all scripts on a duplicate `.blend` file because the upstream shape-key builder has `OVERRIDE = True` and can replace matching keys.

The bundled add-on includes an adapted `apply_modifiers` helper from `przemir/ApplyModifierForObjectWithShapeKeys`. Its separate MIT copyright and permission notice is preserved at `THIRD_PARTY_LICENSES/ApplyModifierForObjectWithShapeKeys-MIT.txt`; this is in addition to the TalkingHead MIT license.


## MetaPerson / AvatarSDK FBX preflight (read-only)

Before running any rename, shape-key generation, or conversion operation, create a non-destructive intake report with Blender:

    blender --background --python modules/avatar3d/tools/blender/inspect-metaperson-fbx.py -- --input "C:\path\to\MetaPerson.fbx" --output "C:\path\to\LUNA-fbx-preflight.json"

The report records the source SHA-256 and size; mesh/object/material counts; armatures and humanoid bone coverage; shape-key names and nonzero vertex deformation; the 52 ARKit channel names; the 15 TalkingHead visemes including AvatarSDK aliases; animation actions; and unresolved texture paths.

The tool imports the FBX into a fresh temporary Blender scene. It never saves the scene or modifies the source file. It does not rename, repair, convert, or certify licensing. A candidate report is only a preflight result: export a separate GLB, run the existing final-model validator, then perform visual acceptance on Windows. Keep the original FBX and any sibling texture folder unchanged.


## Stronger per-mesh validation

The preflight does not combine face channels found on different meshes. Every candidate face mesh is assessed independently for all 52 ARKit names, all 15 visemes, nonzero vertex deformation, and a link to a single armature containing VEIO's complete required humanoid bone set. The neutral \`viseme_sil\` channel is allowed to remain undeformed, matching VEIO's GLB contract. Duplicate aliases and empty facial targets are reported and prevent a candidate from being marked ready.

## Windows launcher

From the repository root in PowerShell:

    .\tools\run-metaperson-preflight.ps1 -FbxPath "C:\path\to\MetaPerson.fbx"

Pass \`-BlenderPath "C:\path\to\blender.exe"\` when Blender is not on PATH or in its standard install folder. The launcher does not install Blender, overwrite an existing report unless \`-Force\` is supplied, and verifies that the source FBX SHA-256 is unchanged after inspection.


## Separate Blender working copy

After the original FBX is available, create an editable Blender project without altering the source:

    blender --background --python modules/avatar3d/tools/blender/prepare-metaperson-workcopy.py -- --input "C:\path\to\MetaPerson.fbx"

The default output is \`MetaPerson.veio-work.blend\` beside the source, plus a JSON provenance manifest. The tool imports the FBX into a clean scene, packs available images, stores the original filename and SHA-256 in scene metadata, and saves a new Blender project. It does not rename bones or shape keys, retarget animations, generate morphs, repair geometry, or export GLB. It refuses to overwrite an existing work copy unless \`--force\` is explicitly passed. Always keep the downloaded FBX unchanged and create another duplicate of the .blend before destructive modeling operations.


## MetaPerson 2.2.0 / legacy export compatibility

See [the VEIO MetaPerson compatibility report](../../../../docs/reports/METAPERSON_VEIO_EXPORT_COMPATIBILITY_AR.md) before selecting a repair path. The official Desktop 2.2.0 release notes dated 2026-12-09 announce Humanoid facial-rig generation, an Armature-root export option and VRM export with facial animations. Older Avatar SDK Cloud API sets named \`mobile_51\` and \`visemes_15\` are not identical to VEIO's strict 52-ARKit / 15-Oculus-channel GLB contract: the published legacy sets contain 51 ARKit names (without \`tongueOut\`) and 14 Oculus visemes plus \`Laughter\` (without \`viseme_sil\`). The updated preflight flags this legacy signature rather than treating \`Laughter\` as a viseme or silently fabricating missing channels.

Official references:
- https://docs.metaperson.avatarsdk.com/business-integration/release_notes/desktop/
- https://avatarsdk.com/facial-rig/
- https://api.avatarsdk.com/doc/head_20/


### One-command Windows work-copy launcher

From the repository root in PowerShell:

    .\tools\prepare-metaperson-workcopy.ps1 -FbxPath "C:\path\to\MetaPerson.fbx"

The launcher discovers Blender or accepts \`-BlenderPath\`, creates a sibling \`.veio-work.blend\` plus JSON provenance manifest, and verifies the original FBX SHA-256 before and after. Use \`-OutputPath\` to choose a separate destination, \`-SkipAnimation\` to omit imported action tracks, or \`-Force\` only to replace the chosen work copy and its manifest. It never targets the source FBX as an output.
