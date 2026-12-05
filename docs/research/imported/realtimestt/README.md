# RealtimeSTT — imported reference

- Upstream: https://github.com/KoljaB/RealtimeSTT
- Ref: master; inspected upstream commit `3574c247c531b8f6ff1f595b319eb400ba499f82`
- License: Apache-2.0; NOTICE retained.
- Purpose: real-time speech-to-text pipeline with VAD, wake-word activation, streaming transcription and pluggable engines.

LUNA has an optional adapter in `modules/core/loky_speech.py::create_realtimestt_recorder`, selected by `LOKY_ASR_BACKEND=realtimestt`. `VoiceWorker` and `ContinuousVoiceWorker` use it for microphone capture and final transcription; the default remains Faster-Whisper. Install `requirements-realtimestt.txt` in a compatible Python 3.11/3.12 environment. No model weights or third-party engine binaries are included here; validate microphone permissions, device lifecycle, and Windows behavior before relying on it.
