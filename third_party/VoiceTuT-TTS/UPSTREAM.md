# VoiceTuT-TTS — upstream provenance and runtime notes

- Upstream: https://github.com/MohammedAly22/VoiceTuT-TTS
- Imported snapshot: `44cba00cd3ddb04b5213353e19e960045e332da7`
- License: Apache-2.0; see LICENSE.
- Included source: inference engine, Egyptian Arabic normalization, speaker registry, CLI, and English/Arabic names data.

The model checkpoint, reference-speaker audio, and OmniVoice source are not bundled here. The upstream project requires installing the OmniVoice backbone separately from https://github.com/k2-fsa/OmniVoice.git and a compatible PyTorch build. Model weights are downloaded from Hugging Face at runtime. This backend is wired as an explicit, non-default output provider through `TTSWorker` in `main.py` and the LUNA-owned `synthesize_voicetut` adapter in `modules/core/loky_speech.py`. Set `LOKY_TTS_BACKEND=voicetut` and `LOKY_VOICETUT_MODEL_PATH` to an already-present local checkpoint containing `reference_speakers/references.json`. The adapter never resolves a Hugging Face model ID or downloads weights; the default remains Edge TTS.

Voice-cloning features must only be used with audio the operator is authorized to use. No reference audio or voice data is included in this repository import.
