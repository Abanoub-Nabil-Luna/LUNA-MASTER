# Aria Photorealistic — LUNA candidate provenance

**Status: isolated candidate; not the production default.**

## Pinned upstream asset

- Repository: https://github.com/tmanas06/ai-companion
- Upstream model: `apps/web/public/models/aria_photorealistic.glb`
- Immutable source revision: current upstream Git blob SHA-1 below (the candidate script verifies it before processing).
- Source size: 32,159,904 bytes.
- Git blob SHA-1: `8b78284934fd06fefe454a2b98b7c4a23a57b152`
- Upstream technical report: https://github.com/tmanas06/ai-companion/blob/master/docs/AVATAR_STUDIO_RESEARCH.md

## Reported model contents

The upstream research report describes the model as a MakeHuman / MPFB2 community-topology female character with:
- 52 ARKit facial blendshapes;
- 15 Oculus visemes;
- 22 CMU phoneme targets and additional MakeHuman macro targets;
- modular base, teeth, eyebrows, eyelashes, ponytail and female elegant-suit meshes;
- a full humanoid skeleton.

These are upstream-reported properties. VEIO must independently validate the actual binary before production use.

## Asset licensing

MakeHuman and MPFB2 document a split license: their core graphical assets (base mesh, proxies, targets, textures, clothes, rigs, poses and expressions) are CC0, while MPFB2 tool code is GPL. The projects state that generated model exports can be used commercially. References:
- https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md
- https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.ASSETS.md
- https://www.makehumancommunity.org/about/license.html

Important limitation: the upstream GLB is a compiled artifact. Before redistributing that exact binary, confirm that every included texture, accessory and any non-core contribution is covered by the cited CC0 asset provenance. The upstream research report is technical documentation, not by itself a complete third-party asset bill of materials. Do not assume that the upstream repository's application code license grants rights to its model.

## Safe preparation workflow

Run from `modules/avatar3d`:

```bash
npm run prepare:aria-candidate
```

The script:
1. downloads the pinned upstream GLB;
2. verifies its byte length and Git blob SHA-1;
3. runs VEIO's existing sparse morph optimizer;
4. validates all required deforming ARKit channels, Oculus visemes, humanoid bones, embedded resources and the 10 MiB runtime limit;
5. writes `assets/LUNA_ARIA_CANDIDATE.glb` and a JSON report locally.

The script deliberately does **not** overwrite `assets/LUNA.glb`. The current Rocketbox fallback remains intact until the Aria candidate passes the contract and Windows visual acceptance.

## Promotion gates

Do not promote Aria to the default LUNA asset until all of the following are true:
- exact model and texture provenance is recorded and redistribution rights are confirmed;
- the strict GLB contract passes (52 genuinely deforming ARKit targets, 15 visemes, required skeleton, self-contained resources, <=10 MiB);
- TalkingHead node and rig compatibility is verified, including eye control, breathing and hand motion;
- visual acceptance passes on the target Windows device;
- performance and memory measurements are recorded.

If the candidate fails because of rig naming or missing required bones, create a Blender conversion/retarget step; do not weaken the validator or create placeholder morph channels.
