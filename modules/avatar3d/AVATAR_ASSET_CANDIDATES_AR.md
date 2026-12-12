# VEIO / LUNA — External Avatar Asset Candidate Audit

Date: 2026-12-11
Decision status: candidate selected for conversion testing; NOT yet the shipped model.
Update 2026-12-12: the conversion pipeline now passes VEIO's strict GLB contract end-to-end on Linux (9.90 MiB candidate); see docs/reports/LUNA_ATTRACTOR_CONVERSION_2026-12-12_AR.md. Visual acceptance and default-model replacement remain required.

## Primary candidate: Attractor Mechanic (CC0)

Upstream project: https://github.com/s0ck3t/VideoIntoBlenderModel
Asset: `assets/rigs/attractor_mechanic_tpose.fbx`
Companion texture: `assets/rigs/attractor_mechanic_tpose.png`
Preview/source project image: `assets/image/attractor_mechanic_tpose.jpg`
Asset register: https://github.com/s0ck3t/VideoIntoBlenderModel/blob/main/assets/LICENCES.md
Machine-readable asset record: https://github.com/s0ck3t/VideoIntoBlenderModel/blob/main/assets/licences.json

Verified project-reported asset metadata:
- CC0-1.0, commercial use permitted, no attribution required.
- Binary FBX, T-pose, embedded and companion 4096x4096 diffuse texture.
- 61-bone humanoid rig, including 30 finger bones and 6 twist helper bones.
- 52 ARKit facial shape keys.
- 28,607 vertices and 63,995 polygons.
- FBX asset size reported by GitHub tree: 21,690,956 bytes; companion PNG: 17,261,422 bytes.

Why it is the leading candidate:
- It is a complete female stylized character, not a blank head or static mesh.
- It already includes the exact 52 ARKit face-channel family that VEIO's current strict model contract expects.
- It has more hand/finger articulation than the current minimum TalkingHead rig.
- CC0 rights are explicitly recorded in the source project's asset register.

Optimization required before adopting:
1. Import the FBX into Blender and inspect the actual face, materials, normals, skeleton, shape-key names and deformation quality.
2. Preserve all 52 facial shape keys and all required humanoid bones.
3. Reduce the 4K texture to 1K first (retain 2K only if visual inspection shows a material benefit).
4. Evaluate mesh reduction only if it preserves the shape keys and silhouette; do not use a destructive decimation pass without validating every face channel.
5. Export a GLB and run VEIO's strict 52 ARKit + 15 Oculus deformation validator.
6. Test it in the actual Windows WebEngine build and compare memory/rendering on the target integrated-GPU device.
7. Record the original CC0 notice and the optimized asset's SHA-256/provenance.

This model is a conversion candidate, not yet accepted as the final LUNA art direction. If the visual inspection is not good enough, retain the CC0 rig/shape-key pipeline and choose another licensed visual base.

## Secondary candidate: HumanForge realistic human

Repository: https://github.com/abdulrehman043/humanforge
- Code: MIT.
- Human asset components: CC0-1.0 (MakeHuman / MPFB and listed community packs).
- The checked manifest reports a 26,756-triangle body, Mixamo rig, 200 shape morphs overall, but only 34 named expression units.
- Its browser-side GLB export is documented at roughly 3 MB with textures and sparse blendshapes.
- It has an excellent customization pipeline for hair, clothes, skin, facial structure and wardrobe.

Decision: strong alternative for visual customization and small model size, but it does not currently meet VEIO's 52 ARKit-channel contract as-is. Do not claim it has 52; 34 named expression units were verified in the published manifest. It may be upgraded by retargeting or generating the missing channels, but that requires deformation work and a new full validator pass.

## Not selected: TLTMedia VALID avatars

Repository: https://github.com/TLTMedia/valid-vrm-avatars
- The README states full 52 ARKit blendshapes.
- The repository identifies the original Google VALID avatars as CC BY 4.0, requiring attribution.
- GitHub tree entries for the VRM files are Git LFS pointer-sized (133 bytes); several GLB assets are very large (one observed file is about 66.8 MB).

Decision: technically interesting, but less attractive for VEIO's low-memory Windows target and adds attribution/redistribution diligence. Keep as a fallback research source, not the current model choice.

## Not selected: AILIS bundled VRM

AILIS code is MIT, but a separate asset-level redistribution license for its bundled VRM was not established in this review. Do not ship it unless that rights question is resolved.

## Integration policy

- Keep the current documented Rocketbox-derived GLB as a fallback until the replacement passes the real validator.
- Do not change the default model path to an untested candidate.
- Preserve VEIO's current TalkingHead/MotionEngine renderer and model-switching contract.
- Keep the product name VEIO and persona name LUNA.
