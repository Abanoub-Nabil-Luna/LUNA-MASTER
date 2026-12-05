# QwenCleo-ASR — upstream provenance and runtime notes

- Upstream: https://github.com/MohammedAly22/QwenCleo-ASR
- Imported snapshot: `a3d37e4596ab048d1469222feeef3af9876f3674`
- License: Apache-2.0; see LICENSE.
- Included: Python inference wrapper, normalization, chunked streaming, optional vLLM client helpers, CLI, and model card.

The Hugging Face model weights and Qwen3-ASR base model are not vendored. Running inference requires the dependencies in `requirements-qwencleo.txt`, a compatible PyTorch installation, and downloading the model from Hugging Face. This backend remains optional and is not wired into LUNA's active ASR path. Performance claims in the upstream README/model card are upstream-reported results and still require a same-audio, same-normalization local benchmark against LUNA's faster-whisper pipeline before choosing a default.
