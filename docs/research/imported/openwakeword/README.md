# openWakeWord — imported reference

- Upstream: https://github.com/dscripka/openWakeWord
- Ref: main; inspected upstream commit `368c03716d1e92591906a84949bc477f3a834455`
- Code license: Apache-2.0 (LICENSE retained).
- Purpose: local wake-word detection for voice activation.

Important licensing boundary: upstream pre-trained model files are separately licensed CC BY-NC-SA 4.0 due to training-data restrictions. No model weights are included in this import. This is a source reference only; it is not wired into LUNA's microphone or wake-word pipeline. Review model provenance, microphone permissions, false-activation behavior, CPU usage, and platform-specific dependencies before integration.
