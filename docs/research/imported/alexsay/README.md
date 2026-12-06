# Alexsay — ملفات مرجعية للصوت وإلغاء الصدى

- Source: https://github.com/andreasbros/alexsay
- Upstream branch: `main`
- Pinned commit: `f0eca45f650b66fff669527e7b7d56fc7fe9119f`
- License: MIT; exact upstream license is retained in `THIRD_PARTY_LICENSE.txt`.

## Selection

25 upstream files were selected: device manifests and documentation, Rust wake-word and wake-engine implementations, LiveKit/Rustpotter engine path, audio and microphone capture, software echo cancellation, wake-word training configuration and scripts, microphone tests, and model/test-data notices.

The AEC reference uses WebRTC AEC3 through the Rust `sonora` package. Audio capture is implemented with `cpal`, resampling with `rubato`, and the wake-word path uses Rustpotter/Tract components.

## Explicit exclusions / limitations

- ONNX model weights and recorded WAV samples were not copied; model/data terms are separate from the repository code license.
- `wake_livekit.rs` loads ONNX weights with `include_bytes!`; without the omitted weights this selected snapshot is not standalone-buildable.
- The upstream model/config uses the wake word “Alexsay”. It is not a trained Arabic “لونا” model.
- This is reference material only. VEIO/LUNA dependencies, audio path and wake-word engine were not changed or activated.
