"""LUNA-owned adapter for the optional local QwenCleo Egyptian-Arabic ASR model.

Only an already-present local checkpoint directory is accepted. This adapter
never resolves a Hugging Face model ID and never downloads weights.
"""
from __future__ import annotations

import tempfile
import threading
import wave
from pathlib import Path
from typing import Any, Callable


class QwenCleoSetupError(RuntimeError):
    """The optional local QwenCleo runtime is not configured or usable."""


class QwenCleoLocalASR:
    def __init__(
        self,
        model_path: str | Path,
        *,
        device: str = "auto",
        engine: Any = None,
        engine_factory: Callable[..., Any] | None = None,
    ):
        self.model_path = Path(model_path).expanduser().resolve()
        if not self.model_path.is_dir():
            raise QwenCleoSetupError(
                "مسار QwenCleo يجب أن يكون مجلد موديل محليًا موجودًا. "
                "لن يتم تنزيل الموديل تلقائيًا."
            )
        self.device = str(device or "auto").strip().lower()
        self._engine = engine
        self._engine_factory = engine_factory
        self._lock = threading.RLock()

    def _load_engine(self):
        with self._lock:
            if self._engine is not None:
                return self._engine
            if self._engine_factory is not None:
                self._engine = self._engine_factory(
                    str(self.model_path), device=self.device
                )
                return self._engine
            try:
                import torch
                from qwencleo_asr import QwenCleoASR
            except ImportError as exc:
                raise QwenCleoSetupError(
                    "QwenCleo غير مثبت. ثبّت الاعتماد الاختياري qwencleo-asr "
                    "وملحقات PyTorch من requirements-optional.txt."
                ) from exc

            device = self.device
            if device == "auto":
                device = "cuda:0" if torch.cuda.is_available() else "cpu"
            if device.startswith("cuda") and not torch.cuda.is_available():
                raise QwenCleoSetupError(
                    "تم اختيار CUDA لـ QwenCleo لكن PyTorch لا يرى بطاقة CUDA."
                )
            if device.startswith("cuda"):
                try:
                    dtype = "bfloat16" if torch.cuda.is_bf16_supported() else "float16"
                except Exception:
                    dtype = "float16"
            else:
                dtype = "float32"
            self._engine = QwenCleoASR(
                model_id=str(self.model_path),
                device=device,
                dtype=dtype,
                default_language="Arabic",
                quiet=True,
            )
            return self._engine

    def transcribe(
        self,
        samples,
        *,
        sample_rate: int = 16_000,
        language: str | None = "Arabic",
    ) -> str:
        try:
            import numpy as np
        except ImportError as exc:
            raise QwenCleoSetupError("QwenCleo يحتاج NumPy.") from exc

        audio = np.asarray(samples, dtype=np.float32).reshape(-1)
        if audio.size == 0:
            return ""
        if sample_rate < 8_000 or sample_rate > 96_000:
            raise ValueError("معدل أخذ عينات الصوت غير مدعوم.")
        pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")
        path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as file:
                path = Path(file.name)
            with wave.open(str(path), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(int(sample_rate))
                output.writeframes(pcm.tobytes())
            engine = self._load_engine()
            result = engine.transcribe(
                str(path),
                language=language or None,
                normalize=False,
            )
            text = getattr(result, "text", result)
            if isinstance(text, dict):
                text = text.get("text", "")
            return str(text or "").strip()
        finally:
            if path is not None:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
