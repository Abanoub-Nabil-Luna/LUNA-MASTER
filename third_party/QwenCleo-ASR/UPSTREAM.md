# QwenCleo-ASR — upstream provenance and runtime notes

- Upstream: https://github.com/MohammedAly22/QwenCleo-ASR
- Imported snapshot: `a3d37e4596ab048d1469222feeef3af9876f3674`
- License: Apache-2.0; see LICENSE.
- Included: Python inference wrapper, normalization, chunked streaming, optional vLLM client helpers, CLI, and model card.

The Hugging Face model weights and Qwen3-ASR base model are not vendored. The operator must provision a compatible checkpoint locally and install `requirements-qwencleo.txt` with a matching PyTorch build. The LUNA-owned adapter `modules/core/loky_qwencleo.py` is wired as an explicit, non-default provider through `modules/core/loky_speech.py`: set `LOKY_ASR_PROVIDER=qwencleo` and point `LOKY_QWENCLEO_MODEL_PATH` to the already-present local checkpoint. It does not resolve remote model IDs or download weights, and it does not silently fall back if QwenCleo fails; the default remains Gemini with local Whisper fallback. Performance claims in the upstream README/model card are upstream-reported and still require a same-audio, same-normalization local benchmark before considering a default change.
