# openWakeWord — imported reference

- Upstream: https://github.com/dscripka/openWakeWord
- Ref: main; inspected upstream commit `368c03716d1e92591906a84949bc477f3a834455`
- Code license: Apache-2.0 (LICENSE retained).
- Purpose: local wake-word detection for voice activation.

Important licensing boundary: upstream pre-trained model files are separately licensed CC BY-NC-SA 4.0 due to training-data restrictions. No model weights are included in this import. The optional backend is wired in `modules/core/lok_wake_word.py::WakeWordWorker`. Select `LOKY_WAKEWORD_BACKEND=openwakeword` and provide `LOKY_OPENWAKEWORD_MODEL_PATH` to a locally stored, properly licensed model. The default remains LUNA's Arabic Whisper-based wake-word path. No model weights are included; the upstream built-in English weights are not treated as an Arabic “LUNA” model, and model provenance/false-activation/device testing remain the operator's responsibility.
