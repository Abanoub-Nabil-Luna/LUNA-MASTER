# Aria Photorealistic — LUNA candidate provenance record

**Status: isolated candidate; NOT the production default. Redistribution is forbidden while the license is unresolved.**

This file is the real provenance and license record for the Aria Photorealistic
candidate. It records the pinned upstream source, the license status verified
against the upstream repository, and the measured results of the conversion
pipeline. It is not a theoretical description.

## Pinned upstream asset

- Repository: https://github.com/tmanas06/ai-companion
- Upstream model: `apps/web/public/models/aria_photorealistic.glb`
- Pinned revision (last upstream commit touching the file):
  `c265b645c9d37816a58ed55b14c3b20f42d57550` (2026-11-06T05:00:28Z)
- Download URL used by the script (immutable):
  `https://raw.githubusercontent.com/tmanas06/ai-companion/c265b645c9d37816a58ed55b14c3b20f42d57550/apps/web/public/models/aria_photorealistic.glb`
- Source size: 32,159,904 bytes (30.68 MiB)
- Source Git blob SHA-1: `8b78284934fd06fefe454a2b98b7c4a23a57b152`
  (verified by the script on every full build)

## License status: UNRESOLVED

- The upstream repository `tmanas06/ai-companion` declares **no license**
  (GitHub API returns `license: null`, verified 2026-12-13).
- MakeHuman / MPFB2 document CC0 for their core graphical assets and GPL for
  tool code, but the upstream GLB is a compiled artifact; those project
  licenses alone do not establish that every texture, accessory and
  non-core contribution inside this binary is redistributable.
- Consequence: `redistributionAllowed: false`. The candidate is `.gitignore`d
  (`assets/LUNA_ARIA_CANDIDATE.glb`, `assets/LUNA_ARIA_CANDIDATE_REPORT.json`)
  and exists only on the machine that ran the preparation script. It must not
  be committed, bundled or shipped in VEIO until the rights are resolved.
- LUNA-MASTER is private; distributing the repository would still distribute
  the file. The local-only rule applies regardless of repository visibility.

## Measured conversion results

Produced by `npm run prepare:aria-candidate` (full build from the pinned
source). The JSON report (`LUNA_ARIA_CANDIDATE_REPORT.json`) holds the same
data plus the full per-texture audit.

| Metric | Result |
| --- | --- |
| Source size | 32,159,904 bytes |
| Output size | 8,108,864 bytes (7.73 MiB) |
| Savings | 74.79% |
| Runtime budget (10 MiB) | within budget |
| Contract verdict | valid, 0 issues |
| ARKit channels | 52/52 present, all with real position deltas |
| Oculus visemes | 15/15 present, all with real position deltas |
| Armature | `Human.rig` renamed to `Armature`, scene root |
| Skeleton | complete TalkingHead joint set in one skin; breathing bones present |
| Eye control | no eye bones; accepted via 8 deforming eye-look ARKit morphs |
| External resources | none (fully self-contained GLB) |

### Viseme retargeting (no fabricated data)

Five Oculus visemes missing from the upstream model are retargeted from the
model's own real phoneme-named shapes. Each retargeted target slot **shares
the source accessor**; no new delta data is invented.

| Viseme | Source shape | Basis |
| --- | --- | --- |
| `viseme_DD` | `d_t_n_19` | d/t/n cluster shape |
| `viseme_nn` | `d_t_n_19` | d/t/n cluster shape (shared) |
| `viseme_SS` | `s_z_15` | s/z cluster shape |
| `viseme_CH` | `sh_ch_jh_zh_16` | sh/ch/j/zh cluster shape |
| `viseme_RR` | `r_13` | r shape |

### Dead-target removal and optimization

- Removed zero-delta dead targets (measured, not name-based): `sil_00`,
  `$md-universal-$fe-$yn-$av$mu-$av$wg`.
- `viseme_sil` kept as the contract's allowed neutral target.
- `tongueOut` kept despite zero deltas: the model has no tongue geometry, so
  the zero channel is authored truth. The contract records the warning
  `tongueOutWithoutTongueGeometry` and the runtime must not drive it. Any
  other zero-delta required channel still fails the contract.
- Dropped 101 morph NORMAL-delta keys (three.js r150+ removed morphNormals;
  POSITION deltas preserved) and garbage-collected 107 orphan accessors.
- Textures recompressed: 19.81 MiB -> 3.02 MiB (<=1024 px, JPEG q85 for opaque
  color/roughness, PNG for normal/alpha maps; originals kept when recompression
  grew the file).

## Preparation workflow

Run from `modules/avatar3d`:

```bash
npm run prepare:aria-candidate            # cached run: revalidate, rewrite report
npm run prepare:aria-candidate -- --refresh   # full build from the pinned source
```

The script downloads the pinned GLB, verifies byte length and Git blob SHA-1,
runs the conversion above, optimizes morph targets, validates the strict
contract, and writes the GLB and JSON report atomically (temp file + rename)
only after validation. The report is rewritten on every run, including cached
runs, and records the license status and promotion blockers. If the cached
candidate stops passing the contract, the script rebuilds from the pinned
source automatically.

The script deliberately does **not** overwrite `assets/LUNA.glb`. The current
Rocketbox fallback remains intact until the Aria candidate passes license
resolution and Windows visual acceptance.

## Trialing the candidate in the TalkingHead viewer (without promotion)

The candidate's node/bone/morph naming is TalkingHead-compatible by contract:
`Armature` scene root, the complete required joint set, 52 ARKit channel names
and 15 Oculus viseme names, with real position deltas on every required
channel. To see it live without touching the default asset:

1. Build and open the local avatar page (`npm run build`, then the built
   `assets/luna_avatar` page, or the dev server).
2. Load `assets/LUNA_ARIA_CANDIDATE.glb` through the existing model file
   picker or by dropping the file onto the window. The runtime's
   `loadModelFile` path accepts any local GLB and runs the same TalkingHead
   compatibility checks as the default model.
3. Exercise visemes (speech), expressions, eye-look morphs and breathing and
   record the results as part of the Windows visual acceptance gate.

Because the file is local-only, this trial never redistributes the asset and
never changes what VEIO ships.

## Promotion gates

Do not promote Aria to the default LUNA asset until all of the following are
true — the structural contract alone is not enough:

1. **License resolved**: exact model and texture provenance recorded and
   redistribution rights confirmed for the compiled binary. *(currently blocking)*
2. Structural GLB contract passes (52 genuinely deforming ARKit targets,
   15 visemes, required skeleton, self-contained resources, <=10 MiB). *(passes)*
3. Visual acceptance on the target Windows device. *(not yet performed)*
4. TalkingHead runtime behavior verified on the promoted model (face, visemes,
   eye gaze, breathing, gestures). *(not yet performed)*
5. Performance and memory measurements recorded on the target device.
   *(not yet performed)*

If the candidate had failed because of rig naming or missing required bones,
the fix is a Blender conversion/retarget step — never weakening the validator
or fabricating morph channels.
