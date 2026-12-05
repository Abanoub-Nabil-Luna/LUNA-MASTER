# QwenCleo-ASR — upstream provenance and runtime notes

- Upstream: https://github.com/MohammedAly22/QwenCleo-ASR
- Imported snapshot: `a3d37e4596ab048d1469222feeef3af9876f3674`
- License: Apache-2.0; see LICENSE.
- Included: Python inference wrapper, normalization, chunked streaming, optional vLLM client helpers, CLI, and model card.

The Hugging Face model weights and Qwen3-ASR base model are not vendored. Running inference requires the dependencies in `requirements-qwencleo.txt`, a compatible PyTorch installation, and downloading the model from Hugging Face. This backend is wired as an explicit, non-default provider through the LUNA-owned adapter `modules/core/loky_qwencleo.py` and `modules/core/loky_speech.py`. Set `LOKY_ASR_PROVIDER=qwencleo` and point `LOKY_QWENCLEO_MODEL_PATH` to an already-present local checkpoint. The adapter does not download weights and does not silently fall back if QwenCleo fails; the default remains Gemini with local Whisper fallback. Performance claims in the upstream README/model card are upstream-reported and still require a same-audio, same-normalization local benchmark before considering a default change.
