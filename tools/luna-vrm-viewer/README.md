# LUNA local VRM viewer

This folder builds VEIO's local-only Three.js renderer bundle.

## Pinned dependencies

- `three@0.186.0`
- `@pixiv/three-vrm@3.6.1`
- `@pixiv/three-vrm-animation@3.6.1`
- `esbuild@0.25.5` (build-time only)

The viewer also uses MIT-licensed AIEmbodied helper modules for VRM idle
animation, joint limits and pose blending. Their source revision and notices are
recorded in `THIRD_PARTY_LICENSES/AIEMBODIED-MIT.txt`. The upstream Capri
procedural animator was reviewed for architecture only; its GPL-3.0 code was
not copied into VEIO.

The Pixiv packages and Three.js are MIT-licensed. The resulting bundle is stored at
`assets/luna_avatar/viewer.bundle.js` and is loaded from the local filesystem.
The viewer does not use a CDN or make network requests at runtime.

## Build once on Windows

From the repository root, run:

```bat
tools\build_luna_vrm_viewer.bat
```

Node.js 22+ and npm are required for this one-time build. The main application
does not require Node.js after the bundle has been generated.

## Model input

VEIO imports one self-contained `.vrm` file (VRM 0.x or VRM 1.0) and stores it
under the ignored local folder `lok_data/avatar_models/`. Models are not
committed to Git or uploaded to a remote service. External file references in
the GLB JSON chunk are rejected.

The renderer caps output at 24fps, uses device pixel ratio 1, disables shadows,
and requests a low-power WebGL context. It remains optional; the existing Qt
avatar stays available when WebEngine/WebGL or a model is unavailable.
