"""loky_speech.py — تحسين الصوت (إدخال/إخراج) والكتابة. منطق نقي قدر الإمكان وقابل للاختبار.

الإدخال الصوتي:
  * UtteranceSegmenter: بيكتشف بداية ونهاية الجملة بالطاقة الصوتية (بدل تسجيل ثابت 5-7 ثواني).
  * record_utterance: بيسجّل لحد ما تسكت، مش أكتر ولا أقل.
  * transcribe: Whisper بإعدادات أحسن للعامية المصرية + فلتر هلوسة + ضبط مستوى الصوت.
الإخراج الصوتي:
  * clean_for_speech: بيشيل الماركداون والكود واللينكات والإيموجي قبل ما الصوت يقرا الرد.
الكتابة:
  * InputHistory: سهم فوق/تحت لاسترجاع رسائلك القديمة (مع حفظ المسودة).
"""
from __future__ import annotations

import os
import queue
import re
import threading
import time
import sys
import tempfile
from pathlib import Path
from collections import deque

SAMPLE_RATE = 16000
FRAME = 320  # 20ms

# ------------------------------------------------------------------ تقسيم الكلام
class UtteranceSegmenter:
    """يستقبل فريمات 20ms ويحدد: ساكت / بيتكلم / خلّص الكلام / ضوضاء قصيرة تتهمل."""

    def __init__(self, end_silence_ms=900, min_speech_ms=300, max_ms=25000, preroll_ms=300,
                 min_on=0.010, on_factor=3.0, off_factor=1.8, start_frames=4):
        self.end_frames = max(1, end_silence_ms // 20)
        self.min_speech_frames = max(1, min_speech_ms // 20)
        self.max_frames = max_ms // 20
        self.start_frames = start_frames
        self.min_on, self.on_factor, self.off_factor = min_on, on_factor, off_factor
        self.preroll = deque(maxlen=max(1, preroll_ms // 20))
        self.reset()

    def reset(self):
        self.floor = None
        self._calib: list[float] = []
        self.speaking = False
        self._loud = 0
        self._silence = 0
        self._voiced = 0
        self._frames: list = []
        self.preroll.clear()

    @staticmethod
    def _rms(frame) -> float:
        n = len(frame)
        if not n:
            return 0.0
        return (sum(float(x) * float(x) for x in frame) / n) ** 0.5

    def feed(self, frame) -> str:
        rms = self._rms(frame)
        if self.floor is None:  # معايرة الضوضاء من أول ~200ms
            self._calib.append(rms)
            self.preroll.append(frame)
            if len(self._calib) >= 10:
                s = sorted(self._calib)
                self.floor = max(s[len(s) // 2], 0.0015)
            return 'idle'
        on = max(self.floor * self.on_factor, self.min_on)
        off = max(self.floor * self.off_factor, self.min_on * 0.6)
        if not self.speaking:
            self.preroll.append(frame)
            if rms >= on:
                self._loud += 1
                if self._loud >= self.start_frames:
                    self.speaking = True
                    self._frames = list(self.preroll)
                    self._voiced = self._loud
                    self._silence = 0
                    return 'speaking'
            else:
                self._loud = 0
                self.floor = 0.97 * self.floor + 0.03 * max(rms, 0.0015)  # تتبّع ضوضاء الغرفة
            return 'idle'
        self._frames.append(frame)
        if rms >= off:
            self._voiced += 1
            self._silence = 0
        else:
            self._silence += 1
        if len(self._frames) >= self.max_frames:
            return 'done'
        if self._silence >= self.end_frames:
            if self._voiced >= self.min_speech_frames:
                return 'done'
            self.speaking = False  # نقرة/كحة قصيرة: اهملها وكمّل استماع
            self._loud = 0
            self._frames = []
            return 'discard'
        return 'speaking'

    def audio(self):
        import numpy as np
        if not self._frames:
            return np.zeros(0, dtype='float32')
        return np.concatenate([np.asarray(f, dtype='float32').reshape(-1) for f in self._frames])


def record_utterance(stop_event: threading.Event | None = None, wait_start_s: float = 8.0,
                     max_s: float = 25.0, end_silence_ms: int = 900, device=None):
    """يسجل جملة واحدة: يستنى لحد ما تبدأ كلام (wait_start_s) ويقفل لما تسكت. None = مفيش كلام."""
    import sounddevice as sd
    stop_event = stop_event or threading.Event()
    q: queue.Queue = queue.Queue(maxsize=600)
    seg = UtteranceSegmenter(end_silence_ms=end_silence_ms, max_ms=int(max_s * 1000))

    def on_audio(indata, frames, timing, status):
        try:
            q.put_nowait(indata[:, 0].copy())
        except queue.Full:
            pass

    start = time.monotonic()
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype='float32',
                        blocksize=FRAME, device=device, callback=on_audio):
        while not stop_event.is_set():
            try:
                frame = q.get(timeout=0.1)
            except queue.Empty:
                if not seg.speaking and time.monotonic() - start > wait_start_s:
                    return None
                continue
            state = seg.feed(frame)
            if state == 'done':
                return seg.audio()
            if not seg.speaking and time.monotonic() - start > wait_start_s:
                return None
    return None


# ------------------------------------------------------------------ Whisper
_whisper = None
_whisper_lock = threading.Lock()
EGYPTIAN_PROMPT = 'ده كلام بالعامية المصرية بين صحاب: ازيك يا لونا، عايز تفتحلي البرنامج ده، شوفلي الطقس النهاردة.'


# Optional Egyptian-first backends imported only after explicit .env selection.
_QWENCLEO = None
_QWENCLEO_LOCK = threading.Lock()
_VOICETUT = None
_VOICETUT_LOCK = threading.Lock()


def _vendor_source(relative: str) -> Path:
    root = Path(__file__).resolve().parents[2]
    source = (root / relative).resolve()
    source.relative_to(root.resolve())  # reject a path that escapes the LUNA project
    if not source.is_dir():
        raise RuntimeError(f"المصدر المحلي للمحرك غير موجود: {relative}")
    value = str(source)
    if value not in sys.path:
        sys.path.insert(0, value)
    return source


def get_qwencleo():
    """Load the Egyptian QwenCleo model only when LOKY_ASR_BACKEND=qwencleo."""
    global _QWENCLEO
    with _QWENCLEO_LOCK:
        if _QWENCLEO is not None:
            return _QWENCLEO
        _vendor_source("third_party/QwenCleo-ASR/src")
        try:
            import torch
            from qwencleo_asr import QwenCleoASR
        except ImportError as exc:
            raise RuntimeError(
                "QwenCleo غير جاهز. نفّذ تثبيت requirements-qwencleo.txt بعد اختيار PyTorch المناسب للجهاز."
            ) from exc
        device = str(os.getenv("LOKY_QWENCLEO_DEVICE", "")).strip()
        if not device:
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        dtype = str(os.getenv("LOKY_QWENCLEO_DTYPE", "")).strip()
        if not dtype:
            dtype = "float16" if device.startswith("cuda") else "float32"
        model_path = str(os.getenv("LOKY_QWENCLEO_MODEL_PATH", "")).strip()
        if not model_path:
            raise RuntimeError(
                "QwenCleo غير مفعّل: حدّد LOKY_QWENCLEO_MODEL_PATH إلى مجلد أوزان محلي. "
                "لن يتم تنزيل أي موديل تلقائيًا."
            )
        model_path = str(Path(model_path).expanduser().resolve())
        if not Path(model_path).is_dir():
            raise RuntimeError("مجلد أوزان QwenCleo المحلي غير موجود: " + model_path)
        try:
            _QWENCLEO = QwenCleoASR(
                model_id=model_path, device=device, dtype=dtype,
                default_language="Arabic", quiet=True,
            )
        except Exception as exc:
            raise RuntimeError(f"تعذر تهيئة QwenCleo ({type(exc).__name__}).") from None
        return _QWENCLEO


def transcribe_qwencleo(samples) -> str:
    """Run the explicitly configured local QwenCleo model on one mono 16 kHz utterance."""
    import numpy as np
    import soundfile as sf

    audio = np.asarray(samples, dtype="float32").reshape(-1)
    if audio.size < int(SAMPLE_RATE * 0.25):
        return ""
    path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="luna_asr_", suffix=".wav", delete=False) as handle:
            path = handle.name
        sf.write(path, reduce_background_noise(boost_level(audio)), SAMPLE_RATE, subtype="PCM_16")
        result = get_qwencleo().transcribe(path, language="Arabic", normalize=False)
        return fix_transcript(getattr(result, "text", str(result)))
    finally:
        if path:
            try:
                os.remove(path)
            except OSError:
                pass


def clean_voicetut_text(text: str) -> str:
    """Normalize and bound input before Egyptian TTS; safe to test without model weights."""
    clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", str(text or ""))
    return re.sub(r"\s+", " ", clean).strip()[:3000]


def synthesize_voicetut(text: str, output_path: str, speaker: str = "Shaker", rate: str = "+0%") -> str:
    """Generate Egyptian Arabic speech from an explicitly configured local VoiceTut checkpoint.

    No Hugging Face IDs or remote checkpoint downloads are accepted.
    """
    global _VOICETUT
    with _VOICETUT_LOCK:
        if _VOICETUT is None:
            _vendor_source("third_party/VoiceTuT-TTS")
            try:
                import torch
                from voicetut_tts import VoiceTutTTS
            except ImportError as exc:
                raise RuntimeError(
                    "VoiceTut غير جاهز. نفّذ تثبيت requirements-voicetut.txt مع OmniVoice وPyTorch المناسب."
                ) from exc
            device = str(os.getenv("LOKY_VOICETUT_DEVICE", "")).strip()
            if not device:
                device = "cuda:0" if torch.cuda.is_available() else "cpu"
            dtype = str(os.getenv("LOKY_VOICETUT_DTYPE", "")).strip()
            if not dtype:
                dtype = "float16" if device.startswith("cuda") else "float32"
            model_path = str(os.getenv("LOKY_VOICETUT_MODEL_PATH", "")).strip()
            if not model_path:
                raise RuntimeError(
                    "VoiceTut غير مفعّل: حدّد LOKY_VOICETUT_MODEL_PATH إلى مجلد أوزان محلي. "
                    "لن يتم تنزيل أي موديل تلقائيًا."
                )
            model_path = str(Path(model_path).expanduser().resolve())
            if not Path(model_path).is_dir():
                raise RuntimeError("مجلد أوزان VoiceTut المحلي غير موجود: " + model_path)
            references = Path(model_path) / "reference_speakers" / "references.json"
            if not references.is_file():
                raise RuntimeError(
                    "مجلد VoiceTut المحلي يجب أن يحتوي reference_speakers/references.json للأصوات المدمجة."
                )
            try:
                _VOICETUT = VoiceTutTTS.from_pretrained(
                    model_path, references=str(references), device=device, dtype=dtype, language="arz"
                )
            except Exception as exc:
                raise RuntimeError(f"تعذر تحميل VoiceTut ({type(exc).__name__}).") from None
    clean = clean_voicetut_text(text)
    if not clean:
        raise ValueError("لا يوجد نص صالح لتحويله إلى صوت.")
    try:
        numeric_rate = float(str(rate).strip().replace("%", "")) / 100.0
    except ValueError:
        numeric_rate = 0.0
    speed = max(0.75, min(1.35, 1.0 + numeric_rate))
    steps = int(os.getenv("LOKY_VOICETUT_STEPS", "32"))
    steps = max(8, min(64, steps))
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    _VOICETUT.synthesize(
        clean, speaker=str(speaker or "Shaker"), output=output_path,
        speed=speed, num_step=steps, normalize=True,
    )
    if not os.path.isfile(output_path) or os.path.getsize(output_path) < 1024:
        raise RuntimeError("VoiceTut لم يُنتج ملف WAV صالحًا.")
    return output_path


def warm_up_asr():
    """Warm the explicitly selected local recognizer for continuous voice."""
    backend = str(os.getenv("LOKY_ASR_BACKEND", "faster-whisper")).strip().lower()
    if backend in {"qwencleo", "qwen", "qwen-cleo"}:
        return get_qwencleo()._ensure_model()
    return get_whisper()


def get_whisper():
    """يحمّل Whisper مرة واحدة. الموديل من LOKY_WHISPER_MODEL (الافتراضي small أدق من base للعامية)."""
    global _whisper
    with _whisper_lock:
        if _whisper is None:
            from faster_whisper import WhisperModel
            name = os.getenv('LOKY_WHISPER_MODEL', 'small')
            try:
                _whisper = WhisperModel(name, device='cpu', compute_type='int8')
            except Exception:
                _whisper = WhisperModel('base', device='cpu', compute_type='int8')
        return _whisper


def boost_level(samples, target_peak=0.7, max_gain=8.0):
    """يرفع الصوت الواطي (ميكروفون ضعيف) من غير ما يكسّره."""
    import numpy as np
    samples = np.asarray(samples, dtype='float32').reshape(-1)
    peak = float(np.abs(samples).max()) if samples.size else 0.0
    if 0.0 < peak < target_peak * 0.5:
        samples = np.clip(samples * min(max_gain, target_peak / peak), -1.0, 1.0)
    return samples


def reduce_background_noise(samples, sample_rate=SAMPLE_RATE, strength=0.65):
    """Optional speech denoising with a graceful local fallback.

    Uses noisereduce when installed; otherwise applies a conservative band-pass
    and soft frame gate. The fallback is noise reduction, not studio-grade separation.
    """
    import numpy as np
    audio = np.asarray(samples, dtype='float32').reshape(-1)
    if audio.size < int(sample_rate * 0.25):
        return audio
    strength = max(0.0, min(float(strength), 1.0))
    if strength <= 0:
        return audio
    if os.getenv('LOKY_USE_NOISEREDUCE', '1').strip().lower() not in ('0', 'false', 'no'):
        try:
            import noisereduce as nr
            reduced = nr.reduce_noise(y=audio, sr=int(sample_rate), prop_decrease=strength,
                                      stationary=False, n_std_thresh_stationary=1.5)
            return np.asarray(reduced, dtype='float32')
        except Exception:
            pass
    # Conservative fallback: attenuate rumble/high-frequency hiss and low-energy frames.
    try:
        from scipy.signal import butter, sosfiltfilt
        sos = butter(3, [75, min(7600, sample_rate * 0.47)], btype='bandpass', fs=sample_rate, output='sos')
        audio = sosfiltfilt(sos, audio).astype('float32')
    except Exception:
        pass
    frame = max(160, int(sample_rate * 0.02))
    usable = (len(audio) // frame) * frame
    if usable >= frame * 8:
        blocks = audio[:usable].reshape(-1, frame)
        rms = np.sqrt(np.mean(blocks * blocks, axis=1) + 1e-12)
        floor = float(np.percentile(rms, 18))
        threshold = max(0.001, floor * 1.8)
        gains = np.clip(rms / threshold, 0.18, 1.0)
        gains = 1.0 - (1.0 - gains) * strength
        blocks *= gains[:, None]
        audio[:usable] = blocks.reshape(-1)
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak > 0.98:
        audio = audio * (0.98 / peak)
    return audio.astype('float32')


def create_realtimestt_recorder():
    """Open the optional RealtimeSTT microphone recorder for a voice worker."""
    try:
        from RealtimeSTT import AudioToTextRecorder
    except ImportError as exc:
        raise RuntimeError(
            "RealtimeSTT غير مثبت. نفّذ تثبيت requirements-realtimestt.txt داخل بيئة Python 3.11 أو 3.12."
        ) from exc
    model = str(os.getenv("LOKY_REALTIME_STT_MODEL", "small")).strip() or "small"
    try:
        return AudioToTextRecorder(model=model, language="ar")
    except TypeError:
        # Older compatible package builds may not expose language at construction.
        return AudioToTextRecorder(model=model)


def transcribe(samples, language='ar') -> str:
    backend = str(os.getenv("LOKY_ASR_BACKEND", "faster-whisper")).strip().lower()
    if backend in {"qwencleo", "qwen", "qwen-cleo"}:
        return transcribe_qwencleo(samples)
    # RealtimeSTT is selected by the microphone workers; file/array callers
    # retain the deterministic LUNA Faster-Whisper path.
    model = get_whisper()
    prepared = reduce_background_noise(boost_level(samples))
    segments, _ = model.transcribe(
        prepared, language=language, beam_size=5, best_of=3,
        temperature=(0.0, 0.2, 0.4), vad_filter=True,
        vad_parameters={'min_silence_duration_ms': 500, 'speech_pad_ms': 200},
        condition_on_previous_text=False, initial_prompt=EGYPTIAN_PROMPT,
        no_speech_threshold=0.6, compression_ratio_threshold=2.4, log_prob_threshold=-1.0)
    parts = []
    for seg in segments:
        if getattr(seg, 'no_speech_prob', 0) > 0.7 and getattr(seg, 'avg_logprob', 0) < -0.9:
            continue  # غالبًا ضوضاء
        parts.append(seg.text.strip())
    return fix_transcript(' '.join(parts))


# ------------------------------------------------------------------ تنظيف النص المسموع
_HALLUCINATIONS = (
    'اشتركوا في القناة', 'اشترك في القناة', 'شكرا على المشاهدة', 'شكرا للمشاهدة', 'شكرا لكم على المشاهدة',
    'ترجمة نانسي', 'ترجمة', 'تمت الترجمة', 'نهاية الفيديو', 'لا تنسوا الاشتراك', 'فعّل الجرس', 'فعل الجرس',
    'amara.org', 'thanks for watching', 'subscribe', 'ماتنساش تشترك', 'اشتركوا بالقناة',
)
_TASHKEEL = re.compile(r'[\u064B-\u0652\u0640]')


def _norm(text: str) -> str:
    t = _TASHKEEL.sub('', text.lower())
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    return re.sub(r'[^\w\s]', ' ', t).strip()


def is_hallucination(text: str) -> bool:
    t = _norm(text)
    if not t:
        return True
    if any(_norm(h) in t for h in _HALLUCINATIONS) and len(t.split()) <= 8:
        return True
    prompt_words = set(_norm(EGYPTIAN_PROMPT).split())
    words = t.split()
    if len(words) >= 5 and sum(w in prompt_words for w in words) / len(words) > 0.8:
        return True  # رجّع البرومبت بدل الكلام
    return False


def fix_transcript(text: str) -> str:
    """تنضيف ناتج Whisper: هلوسة، تكرار، مسافات، أرقام."""
    text = (text or '').strip()
    if not text or is_hallucination(text):
        return ''
    text = text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
    text = _TASHKEEL.sub('', text)
    words = text.split()
    out: list[str] = []
    for w in words:  # كلمة اتكررت أكتر من ٣ مرات ورا بعض = تهويم، خلي مرتين بس
        if len(out) >= 2 and out[-1] == w and out[-2] == w:
            continue
        out.append(w)
    text = ' '.join(out)
    text = re.sub(r'\s+([،,.؟?!])', r'\1', text)
    text = re.sub(r'([.!؟?،])\1{2,}', r'\1', text)
    return text.strip()


_WAKE_PREFIX = re.compile(r'^\s*(?:يا\s+)?(?:لونا|luna|لوكي|لوك|loky|lok)\s*[,،:\-]*\s*', re.I)


def strip_wake_prefix(text: str) -> str:
    """«لونا افتح كروم» → «افتح كروم» علشان الأوامر تتعرف. لو مفيش كلام بعد الاسم نسيبها."""
    stripped = _WAKE_PREFIX.sub('', text or '', count=1).strip()
    return stripped or (text or '').strip()


# ------------------------------------------------------------------ الصوت المنطوق
_CODE_FENCE = re.compile(r'```.*?```', re.S)
_URL = re.compile(r'https?://\S+|www\.\S+')
_MD_LINK = re.compile(r'\[([^\]]+)\]\((?:[^)]+)\)')
_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d\u2B50\u2B06\u23E9-\u23FA\u25A0-\u25FF\u2190-\u21FF]')
_TABLE_RULE = re.compile(r'^\s*\|?[\s:|-]{3,}\|?\s*$')
_SENT_END = re.compile(r'[.!؟?]\s|\n')


def clean_for_speech(text: str, max_chars: int = 900) -> str:
    """يجهّز الرد للنطق: من غير رموز ماركداون/كود/لينكات/إيموجي، ومقصوص عند نهاية جملة."""
    text = str(text or '')
    text = text.split('🌐')[0]  # قايمة المصادر مش بتتقرا
    text = _CODE_FENCE.sub(' (ده كود، هتلاقيه مكتوب قدامك). ', text)
    text = _MD_LINK.sub(r'\1', text)
    text = _URL.sub('', text)
    lines = []
    for line in text.splitlines():
        if _TABLE_RULE.match(line) or re.match(r'^\s*(?:-{3,}|\*{3,}|_{3,})\s*$', line):
            continue
        line = re.sub(r'^\s*#{1,6}\s*', '', line)
        line = re.sub(r'^\s*>\s?', '', line)
        line = re.sub(r'^\s*[-*•]\s+', '', line)
        line = line.replace('|', '، ')
        line = re.sub(r'[`*_~]+', '', line)
        line = _EMOJI.sub('', line).strip()
        if not line:
            continue
        if line[-1] not in '.!؟?،:؛…':
            line += '.'
        lines.append(line)
    text = ' '.join(lines)
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    last = max((m.end() for m in _SENT_END.finditer(cut + ' ')), default=0)
    if last < max_chars * 0.5:
        last = cut.rfind(' ') if cut.rfind(' ') > 0 else max_chars
    return cut[:last].strip() + ' وباقي الكلام مكتوب قدامك.'


# ------------------------------------------------------------------ تاريخ الكتابة
class InputHistory:
    """سهم ↑/↓ في مربع الكتابة لاسترجاع رسائلك القديمة، ومسودتك الحالية متضيعش."""

    def __init__(self, limit=100):
        self.items: list[str] = []
        self.limit = limit
        self.pos: int | None = None
        self.draft = ''

    def push(self, text: str):
        text = (text or '').strip()
        if text and (not self.items or self.items[-1] != text):
            self.items.append(text)
            self.items = self.items[-self.limit:]
        self.pos, self.draft = None, ''

    def prev(self, current: str = '') -> str | None:
        if not self.items:
            return None
        if self.pos is None:
            self.draft, self.pos = current, len(self.items)
        if self.pos == 0:
            return None
        self.pos -= 1
        return self.items[self.pos]

    def next(self) -> str | None:
        if self.pos is None:
            return None
        self.pos += 1
        if self.pos >= len(self.items):
            self.pos = None
            return self.draft
        return self.items[self.pos]
