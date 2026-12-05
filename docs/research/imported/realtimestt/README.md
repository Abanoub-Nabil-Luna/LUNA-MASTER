# RealtimeSTT — imported reference

- Upstream: https://github.com/KoljaB/RealtimeSTT
- Ref: master; inspected upstream commit `3574c247c531b8f6ff1f595b319eb400ba499f82`
- License: Apache-2.0; NOTICE retained.
- Purpose: real-time speech-to-text pipeline with VAD, wake-word activation, streaming transcription and pluggable engines.

This is a reference snapshot, not a working integration. The project contains multiple ASR engines and optional backends with their own licenses and model terms; audit each before enabling. It also needs audio-device permissions, lifecycle/threading review, and platform-specific dependency checks. No model weights or third-party engine binaries are included here.
