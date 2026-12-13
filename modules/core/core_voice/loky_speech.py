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

import base64
import io
import json
import os
import queue
import re
import threading
import time
import urllib.request
import wave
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
        self._extensions = 0  # تمديدات استماع مسموحة عبر كشف نهاية الدور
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
                try:
                    from loky_turn_detection import should_close_utterance
                    if not should_close_utterance(self._frames, self.end_frames, self._silence):
                        if self._extensions < 2:
                            self._extensions += 1
                            self._silence = 0  # وقفة داخل الجملة: كمّل استماع (بحد أقصى تمديدين)
                            return 'speaking'
                except Exception:
                    pass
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


def transcribe(samples, language='ar') -> str:
    """Gemini أساسي، Whisper محلي بديل، وQwenCleo المحلي خيار صريح.

    - LOKY_ASR_PROVIDER=auto (الافتراضي): Gemini عند توفر المفتاح، ثم Whisper المحلي عند الفشل.
    - LOKY_ASR_PROVIDER=gemini: Gemini فقط؛ الفشل معلن بلا رجوع مخفي.
    - LOKY_ASR_PROVIDER=local: Whisper المحلي فقط.
    - LOKY_ASR_PROVIDER=qwencleo: QwenCleo من checkpoint محلي محدد؛ لا تنزيل ولا fallback مخفي.
    """
    backend = os.getenv('LOKY_ASR_BACKEND', 'faster-whisper').strip().lower()
    provider = os.getenv('LOKY_ASR_PROVIDER', 'auto').strip().lower()
    if backend in {'qwencleo', 'qwen'} or provider == 'qwencleo':
        return _transcribe_qwencleo(samples, language)
    if backend in {'realtimestt', 'realtime-stt'}:
        raise RuntimeError(
            'RealtimeSTT يلتقط الميكروفون بنفسه؛ استخدم مسار التسجيل المخصص له من واجهة LUNA.'
        )
    if backend not in {'faster-whisper', 'whisper', 'local'}:
        raise RuntimeError(f'قيمة LOKY_ASR_BACKEND غير مدعومة: {backend}')
    if provider not in ('auto', 'gemini', 'local'):
        provider = 'auto'
    if provider in ('auto', 'gemini'):
        if provider == 'gemini' and not gemini_key():
            raise RuntimeError('LOKY_ASR_PROVIDER=gemini لكن GEMINI_API_KEY مفقود في البيئة')
        try:
            return fix_transcript(transcribe_gemini(samples, language))
        except Exception:
            if provider == 'gemini':
                raise  # الوضع الصريح: الفشل معلن — لا رجوع مخفي ولا نص مزيّف
    return _transcribe_local(samples, language)


def gemini_key() -> str:
    """مفتاح Gemini من البيئة فقط — لا يُكتب في ملف أو لوج أبدًا."""
    return os.getenv('GEMINI_API_KEY', '').strip()


def _http_post_json(url: str, headers: dict, payload: dict, timeout: float = 30.0) -> dict:
    """POST واحد JSON — نفس نمط loky_providers: المفتاح في الهيدر مش في الرابط."""
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode('utf-8'),
        headers={**headers, 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _wav_bytes(samples, sample_rate: int = SAMPLE_RATE) -> bytes:
    """يغلّف العينات في حاوية WAV حقيقية (PCM 16-bit mono) — قابل للفحص بالـwave القياسي."""
    import numpy as np
    audio = np.asarray(samples, dtype='float32').reshape(-1)
    audio = np.clip(audio, -1.0, 1.0)
    pcm = (audio * 32767.0).astype('<i2').tobytes()
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(sample_rate))
        w.writeframes(pcm)
    return buf.getvalue()


def transcribe_gemini(samples, language='ar', transport=None) -> str:
    """تعرف الكلام عبر Gemini — يرفع استثناء عند أي فشل أو نص فارغ (لا صمت ولا ادعاء).

    الصوت يُرسل inline في طلب واحد (حتى ~25 ثانية = حد التقسيم الحالي)، والمفتاح
    في الهيدر فقط. language يُمرر في التعليمات النصية لأن inline_data بلا حقل لغة.
    """
    key = gemini_key()
    if not key:
        raise RuntimeError('GEMINI_API_KEY مفقود — لا يمكن استخدام Gemini للتعرف')
    b64 = base64.b64encode(_wav_bytes(samples)).decode('ascii')
    prompt = (f'انسخ الصوت حرفيًا كما نطق به المتحدث (لغة: {language}، عامية مصرية). '
              'أعد النص المنطوق فقط: بلا شرح، بلا تعليق، بلا تنسيق ماركداون.')
    payload = {'contents': [{'role': 'user', 'parts': [
        {'text': prompt},
        {'inline_data': {'mime_type': 'audio/wav', 'data': b64}},
    ]}]}
    base = os.getenv('LOKY_GEMINI_BASE_URL',
                     'https://generativelanguage.googleapis.com/v1beta').rstrip('/')
    model = os.getenv('LOKY_ASR_GEMINI_MODEL', 'gemini-2.0-flash')
    url = f'{base}/models/{model}:generateContent'
    post = transport or _http_post_json
    data = post(url, {'x-goog-api-key': key}, payload)
    parts = (((data.get('candidates') or [{}])[0].get('content') or {}).get('parts')) or []
    text = ''.join(str(p.get('text', '')) for p in parts).strip()
    if not text:
        raise RuntimeError('Gemini أرجع نصًا فارغًا للتعرف على الصوت')
    return text


def _transcribe_local(samples, language='ar') -> str:
    """مسار Whisper المحلي الكامل — نفس الإعدادات الأصلية للعامية المصرية."""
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


# ------------------------------------------------------------------ realtime and startup adapters
def create_realtimestt_recorder():
    """Create an explicitly selected RealtimeSTT recorder from a local model folder."""
    from pathlib import Path

    configured = os.getenv('LOKY_REALTIME_STT_MODEL_PATH', '').strip().strip('"')
    if not configured:
        raise RuntimeError(
            'RealtimeSTT يحتاج LOKY_REALTIME_STT_MODEL_PATH إلى مجلد Faster-Whisper محلي موجود. '
            'لن يتم تنزيل أوزان التفريغ تلقائيًا.'
        )
    model_path = Path(configured).expanduser().resolve()
    if not model_path.is_dir():
        raise RuntimeError(
            f'مجلد نموذج RealtimeSTT غير موجود: {model_path}. '
            'حدد مجلد نموذج محليًا صالحًا بدل اسم النموذج فقط.'
        )
    try:
        from RealtimeSTT import AudioToTextRecorder
    except ImportError as exc:
        raise RuntimeError(
            'RealtimeSTT غير مثبت. ثبّت المتطلبات الاختيارية من requirements-realtimestt.txt.'
        ) from exc

    device = os.getenv('LOKY_REALTIME_STT_DEVICE', 'cpu').strip().lower() or 'cpu'
    compute_type = os.getenv(
        'LOKY_REALTIME_STT_COMPUTE_TYPE',
        'int8' if device == 'cpu' else 'float16',
    ).strip() or ('int8' if device == 'cpu' else 'float16')
    language = os.getenv('LOKY_REALTIME_STT_LANGUAGE', 'ar').strip() or 'ar'
    return AudioToTextRecorder(
        model=str(model_path),
        download_root=str(model_path.parent),
        language=language,
        device=device,
        compute_type=compute_type,
        use_microphone=True,
        spinner=False,
        no_log_file=True,
        print_transcription_time=False,
        enable_realtime_transcription=False,
        initial_prompt=EGYPTIAN_PROMPT,
    )


def warm_up_asr() -> str:
    """Validate and warm the ASR backend chosen by the owner before continuous listening."""
    backend_env = os.getenv('LOKY_ASR_BACKEND')
    backend = (backend_env or 'faster-whisper').strip().lower()
    provider = os.getenv('LOKY_ASR_PROVIDER', 'auto').strip().lower()
    qwen_selected = backend in {'qwencleo', 'qwen'} or provider == 'qwencleo'
    if not qwen_selected and backend_env is None and provider in {'', 'auto'}:
        # نقطة فحص محلية مهيأة دون تثبيت محرك آخر = اختيار المالك الصريح لـ QwenCleo.
        qwen_selected = bool(os.getenv('LOKY_QWENCLEO_MODEL_PATH', '').strip().strip('"'))
    if qwen_selected:
        adapter = _get_qwencleo_asr()
        loader = getattr(adapter, '_load_engine', None)
        if callable(loader):
            loader()
        return 'qwencleo'
    if backend in {'realtimestt', 'realtime-stt'}:
        # The recorder is created by the worker that owns microphone capture.
        # Validate its local checkpoint and package now without starting a second microphone.
        from pathlib import Path
        configured = os.getenv('LOKY_REALTIME_STT_MODEL_PATH', '').strip().strip('"')
        if not configured or not Path(configured).expanduser().is_dir():
            raise RuntimeError(
                'RealtimeSTT يحتاج LOKY_REALTIME_STT_MODEL_PATH إلى مجلد نموذج محلي موجود.'
            )
        try:
            import RealtimeSTT  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                'RealtimeSTT غير مثبت. ثبّت requirements-realtimestt.txt.'
            ) from exc
        return 'realtimestt'
    if backend not in {'faster-whisper', 'whisper', 'local'}:
        raise RuntimeError(f'قيمة LOKY_ASR_BACKEND غير مدعومة: {backend}')
    # Preserve the existing eager warm-up in continuous voice, including its local fallback.
    get_whisper()
    return 'faster-whisper'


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

# ------------------------------------------------------------------ optional local speech backends
_QWENCLEO_LOCK = threading.Lock()
_QWENCLEO_INSTANCE = None
_QWENCLEO_MODEL_PATH = None

def _get_qwencleo_asr():
    """Load the optional QwenCleo adapter from an explicit local checkpoint only."""
    global _QWENCLEO_INSTANCE, _QWENCLEO_MODEL_PATH
    from pathlib import Path

    configured = os.getenv('LOKY_QWENCLEO_MODEL_PATH', '').strip()
    if not configured:
        raise RuntimeError(
            'QwenCleo اختياري ويتطلب LOKY_QWENCLEO_MODEL_PATH إلى checkpoint محلي موجود. '
            'لن يتم تنزيل أوزان تلقائيًا.'
        )
    model_path = Path(configured).expanduser().resolve()
    if not model_path.is_dir():
        raise RuntimeError(f'مجلد checkpoint الخاص بـ QwenCleo غير موجود: {model_path}')
    with _QWENCLEO_LOCK:
        if _QWENCLEO_INSTANCE is not None and _QWENCLEO_MODEL_PATH == model_path:
            return _QWENCLEO_INSTANCE
        try:
            from loky_qwencleo import QwenCleoLocalASR
        except ImportError as exc:
            raise RuntimeError(
                'محرك QwenCleo غير مثبت. ثبّت requirements-qwencleo.txt في بيئة منفصلة متوافقة.'
            ) from exc
        device = os.getenv('LOKY_QWENCLEO_DEVICE', 'auto').strip() or 'auto'
        _QWENCLEO_INSTANCE = QwenCleoLocalASR(model_path, device=device)
        _QWENCLEO_MODEL_PATH = model_path
        return _QWENCLEO_INSTANCE


def _transcribe_qwencleo(samples, language='ar') -> str:
    """Run QwenCleo explicitly; errors are surfaced and never silently sent to cloud/Whisper."""
    adapter = _get_qwencleo_asr()
    language_name = 'English' if str(language or '').lower().startswith('en') else 'Arabic'
    result = adapter.transcribe(samples, sample_rate=SAMPLE_RATE, language=language_name)
    return fix_transcript(str(result or ''))


# ---------------------------------------------------------------- Kokoro (اختياري)
_KOKORO_LOCK = threading.Lock()
_KOKORO_PIPELINE = None
_KOKORO_PIPELINE_KEY = None


def _get_kokoro_pipeline():
    """Load Kokoro (ONNX) only from an already-present local model directory; never downloads."""
    global _KOKORO_PIPELINE, _KOKORO_PIPELINE_KEY
    from pathlib import Path

    configured = os.getenv('LOKY_KOKORO_MODEL_PATH', '').strip()
    if not configured:
        raise RuntimeError(
            'Kokoro اختياري ويتطلب LOKY_KOKORO_MODEL_PATH إلى مجلد محلي يحتوي '
            'ملف .onnx ومجلد espeak-ng-data. لن يتم تنزيل موديل تلقائيًا.'
        )
    model_dir = Path(configured).expanduser().resolve()
    if not model_dir.is_dir():
        raise RuntimeError(f'مجلد نموذج Kokoro غير موجود: {model_dir}')
    onnx_files = sorted(p for p in model_dir.glob('*.onnx') if p.is_file())
    if not onnx_files:
        raise RuntimeError('ملف kokoro .onnx غير موجود داخل LOKY_KOKORO_MODEL_PATH.')
    espeak_dir = model_dir / 'espeak-ng-data'
    if not espeak_dir.is_dir():
        raise RuntimeError('مجلد espeak-ng-data غير موجود داخل LOKY_KOKORO_MODEL_PATH.')

    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise RuntimeError('Kokoro غير مثبت. ثبّت requirements-optional.txt (kokoro-onnx) أولًا.') from exc

    key = str(model_dir)
    with _KOKORO_LOCK:
        if _KOKORO_PIPELINE is not None and _KOKORO_PIPELINE_KEY == key:
            return _KOKORO_PIPELINE
        _KOKORO_PIPELINE = Kokoro(str(onnx_files[0]), str(espeak_dir))
        _KOKORO_PIPELINE_KEY = key
        return _KOKORO_PIPELINE


def synthesize_kokoro(text: str, output_path: str, voice: str = '', rate: str = '0%') -> str:
    """Synthesize locally with Kokoro (ONNX). Explicitly selected only; Arabic quality is experimental."""
    cleaned = clean_voicetut_text(text, max_chars=2000)
    if not cleaned:
        raise RuntimeError('لا يوجد نص صالح للتحويل الصوتي عبر Kokoro.')
    engine = _get_kokoro_pipeline()
    selected_voice = str(voice or os.getenv('LOKY_KOKORO_VOICE', '')).strip() or 'af_heart'
    language = str(os.getenv('LOKY_KOKORO_LANG', 'en-us')).strip()
    speed = _voicetut_speed(rate)
    try:
        samples, sample_rate = engine.create(cleaned, voice=selected_voice, speed=speed, lang=language)
    except Exception as exc:
        raise RuntimeError(f'فشل تركيب الصوت عبر Kokoro: {type(exc).__name__}') from exc
    try:
        import wave

        import numpy as np
    except ImportError as exc:
        raise RuntimeError('كتابة WAV تحتاج numpy المثبت مع متطلبات المشروع.') from exc
    with wave.open(output_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sample_rate))
        wf.writeframes((np.clip(np.asarray(samples, dtype=float), -1.0, 1.0) * 32767).astype('<i2').tobytes())
    return output_path


# ---------------------------------------------------------------- WhisperX (اختياري)
_WHISPERX_LOCK = threading.Lock()
_WHISPERX_MODEL = None
_WHISPERX_MODEL_KEY = None


def _get_whisperx_model():
    """Load WhisperX only from a local model directory; remote Hugging Face ids are rejected."""
    global _WHISPERX_MODEL, _WHISPERX_MODEL_KEY
    from pathlib import Path

    configured = os.getenv('LOKY_WHISPERX_MODEL_PATH', '').strip()
    if not configured:
        raise RuntimeError(
            'WhisperX اختياري ويتطلب LOKY_WHISPERX_MODEL_PATH إلى مجلد نموذج محلي. '
            'لا يُسمح بمعرفات Hugging Face بعيدة ولا تنزيل تلقائي.'
        )
    model_dir = Path(configured).expanduser().resolve()
    if not model_dir.is_dir():
        raise RuntimeError(f'مجلد نموذج WhisperX غير موجود: {model_dir}')
    try:
        import whisperx
    except ImportError as exc:
        raise RuntimeError('WhisperX غير مثبت. ثبّت requirements-optional.txt (whisperx) أولًا.') from exc
    device = 'cuda' if os.getenv('LOKY_WHISPERX_DEVICE', '').strip().lower() == 'cuda' else 'cpu'
    compute = os.getenv('LOKY_WHISPERX_COMPUTE', '').strip() or ('float16' if device == 'cuda' else 'int8')
    key = (str(model_dir), device, compute)
    with _WHISPERX_LOCK:
        if _WHISPERX_MODEL is not None and _WHISPERX_MODEL_KEY == key:
            return _WHISPERX_MODEL
        _WHISPERX_MODEL = whisperx.load_model(str(model_dir), device=device, compute_type=compute)
        _WHISPERX_MODEL_KEY = key
        return _WHISPERX_MODEL


def _transcribe_whisperx(samples, language='ar') -> str:
    """Run WhisperX explicitly selected; errors surface and never fall back silently."""
    model = _get_whisperx_model()
    lang = str(language or '').lower()
    lang_code = None if lang in ('', 'auto') else ('en' if lang.startswith('en') else 'ar')
    batch = int(os.getenv('LOKY_WHISPERX_BATCH', '8') or 8)
    try:
        result = model.transcribe(samples, batch_size=max(1, batch), language=lang_code)
    except Exception as exc:
        raise RuntimeError(f'فشل التفريغ عبر WhisperX: {type(exc).__name__}') from exc
    segments = result.get('segments', []) if isinstance(result, dict) else []
    return fix_transcript(' '.join(str(s.get('text', '')).strip() for s in segments).strip())


_VOICETUT_LOCK = threading.Lock()
_VOICETUT_ENGINE = None
_VOICETUT_ENGINE_KEY = None


def clean_voicetut_text(text: str, max_chars: int = 3000) -> str:
    """Remove control bytes, escaped control sequences, and collapse whitespace."""
    text = str(text or '')
    text = re.sub(r'\\(?:[nrt]|x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4})', ' ', text)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:max(0, int(max_chars))]


def _get_voicetut_engine():
    """Load VoiceTuT only from an already-present local checkpoint and references file."""
    global _VOICETUT_ENGINE, _VOICETUT_ENGINE_KEY
    from pathlib import Path

    configured = os.getenv('LOKY_VOICETUT_MODEL_PATH', '').strip()
    if not configured:
        raise RuntimeError(
            'VoiceTuT اختياري ويتطلب LOKY_VOICETUT_MODEL_PATH إلى checkpoint محلي '
            'يحتوي reference_speakers/references.json. لن يتم تنزيل موديل تلقائيًا.'
        )
    model_path = Path(configured).expanduser().resolve()
    if not model_path.is_dir():
        raise RuntimeError(f'مجلد checkpoint الخاص بـ VoiceTuT غير موجود: {model_path}')
    references = (model_path / 'reference_speakers' / 'references.json').resolve()
    if not references.is_file() or not references.is_relative_to(model_path):
        raise RuntimeError(
            'ملف reference_speakers/references.json غير موجود داخل checkpoint الخاص بـ VoiceTuT.'
        )

    try:
        import torch
        from voicetut_tts import VoiceTutTTS
    except ImportError as exc:
        raise RuntimeError(
            'VoiceTuT غير مثبت. ثبّت requirements-voicetut.txt وOmniVoice وPyTorch المتوافق أولًا.'
        ) from exc

    requested_device = os.getenv('LOKY_VOICETUT_DEVICE', '').strip().lower()
    device = requested_device if requested_device and requested_device != 'auto' else ('cuda:0' if torch.cuda.is_available() else 'cpu')
    if device == 'cpu':
        try:
            import psutil
            minimum_gb = max(2.0, min(7.0, float(os.getenv('LOKY_VOICETUT_MIN_FREE_GB', '4.0'))))
            available_gb = psutil.virtual_memory().available / (1024 ** 3)
            if available_gb < minimum_gb:
                raise RuntimeError(
                    f'ذاكرة RAM الحرة {available_gb:.1f}GB فقط؛ VoiceTuT يحتاج مساحة أكبر '
                    f'لتحميل checkpoint المصري (الحد المبدئي {minimum_gb:.1f}GB).'
                )
        except ImportError:
            pass
    if device.startswith('cuda') and not torch.cuda.is_available():
        raise RuntimeError('تم اختيار CUDA لـ VoiceTuT لكن PyTorch لا يرى بطاقة CUDA.')
    dtype = os.getenv('LOKY_VOICETUT_DTYPE', '').strip()
    dtype = dtype or ('float16' if device.startswith('cuda') else 'float32')
    if dtype not in ('float16', 'bfloat16', 'float32'):
        raise ValueError('LOKY_VOICETUT_DTYPE يجب أن يكون float16 أو bfloat16 أو float32.')

    key = (str(model_path), device, dtype)
    with _VOICETUT_LOCK:
        if _VOICETUT_ENGINE is not None and _VOICETUT_ENGINE_KEY == key:
            return _VOICETUT_ENGINE
        _VOICETUT_ENGINE = VoiceTutTTS.from_pretrained(
            str(model_path),
            references=str(references),
            device=device,
            dtype=dtype,
            language='ar',
        )
        _VOICETUT_ENGINE_KEY = key
        return _VOICETUT_ENGINE


def _voicetut_speed(rate: str) -> float:
    """Convert Edge-TTS-style percentage rates (e.g. '-5%') to VoiceTuT speed."""
    match = re.fullmatch(r'\s*([+-]?\d+(?:\.\d+)?)%\s*', str(rate or '-5%'))
    if not match:
        raise ValueError('سرعة VoiceTuT يجب أن تكون نسبة مئوية مثل -5% أو +10%.')
    return max(0.5, min(2.0, 1.0 + float(match.group(1)) / 100.0))


def synthesize_voicetut(
    text: str, output_path: str, speaker: str = 'Yasmin', rate: str = '-5%',
    *, speed: float | None = None,
) -> str:
    """Synthesize Egyptian Arabic with VoiceTuT using a locally provisioned model."""
    cleaned = clean_voicetut_text(text)
    if not cleaned:
        raise ValueError('لا يوجد نص صالح لتحويله إلى صوت.')
    from pathlib import Path

    destination = Path(output_path).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    engine = _get_voicetut_engine()
    engine.synthesize(
        cleaned,
        speaker=str(speaker or 'Yasmin'),
        language='ar',
        output=str(destination),
        speed=_voicetut_speed(rate) if speed is None else max(0.5, min(2.0, float(speed))),
    )
    if not destination.is_file() or destination.stat().st_size <= 44:
        raise RuntimeError('VoiceTuT لم ينتج ملف WAV صالحًا.')
    return str(destination)


# ------------------------------------------------------------------ Arabic character alignment for LUNA lip-sync
_ARABIC_ALIGN_LOCK = threading.RLock()
_ARABIC_ALIGN_MODEL = None
_ARABIC_ALIGN_METADATA = None
_ARABIC_ALIGN_FUNCTION = None

# Grapheme -> closest existing Oculus viseme. WhisperX provides character timing,
# not phoneme labels or missing Arabic vowel diacritics, so this mapping remains
# an approximation until LUNA's Egyptian Arabic voice/model is calibrated.
_ARABIC_CHAR_VISEMES = {
    **{char: "PP" for char in "بم"},
    "ف": "FF",
    **{char: "TH" for char in "ثذظ"},
    **{char: "DD" for char in "تدطض"},
    **{char: "KK" for char in "كقخغج"},
    **{char: "SS" for char in "سزصش"},
    "ن": "NN",
    "ر": "RR",
    "ل": "DD",
    **{char: "AA" for char in "اٱأإآءعحهة"},
    "ي": "I",
    "ئ": "I",
    "ى": "AA",
    "و": "U",
    "ؤ": "U",
    "َ": "AA",
    "ً": "AA",
    "ِ": "I",
    "ٍ": "I",
    "ُ": "U",
    "ٌ": "U",
}


_ARABIC_DIACRITIC_VISEMES = {
    "\u064b": "AA",  # fathatan
    "\u064e": "AA",  # fatha
    "\u064d": "I",   # kasratan
    "\u0650": "I",   # kasra
    "\u064c": "U",   # dammatan
    "\u064f": "U",   # damma
    # Sukun and shadda do not introduce a new mouth vowel shape.
}


def _arabic_grapheme_visemes(char: str) -> list[str]:
    """Resolve one aligned Arabic grapheme into a consonant and optional haraka.

    WhisperX timestamps graphemes, not acoustic phonemes. If a grapheme carries
    an explicit short-vowel mark, split its interval so the mouth can transition
    from the consonant closure/shape to the nearest available vowel viseme.
    """
    import unicodedata

    value = unicodedata.normalize("NFD", str(char or ""))
    if not value or value.isspace() or value == "ـ":
        return []

    consonant = None
    vowel = None
    for part in value:
        if part in _ARABIC_DIACRITIC_VISEMES:
            vowel = _ARABIC_DIACRITIC_VISEMES[part]
            continue
        if part == "ـ" or unicodedata.combining(part):
            continue
        mapped = _ARABIC_CHAR_VISEMES.get(part)
        if consonant is None and mapped:
            consonant = mapped

    if consonant and vowel and consonant != vowel:
        return [consonant, vowel]
    resolved = consonant or vowel
    return [resolved] if resolved else []


def arabic_character_viseme(char: str) -> str | None:
    """Return the primary nearest Oculus viseme for one Arabic grapheme."""
    sequence = _arabic_grapheme_visemes(char)
    return sequence[0] if sequence else None


_SUN_LETTERS = "تثدذرزسشصضطظلن"


def _article_assimilation_dropped(items) -> set[int]:
    """Indices of article «ل» items geminated into a following sun letter.

    In word-initial «ال» + sun letter («الشمس» → «اشّمس») the ل has no
    independent articulation, so its viseme event is dropped. Word-initial is
    required: the ا must follow a word boundary (space or list start), which
    keeps cross-word sequences like «قرأ لونا» untouched. Article after common
    prefixes (بال، فال...) is left untouched here — conservative until
    phonetic calibration, unlike the WordBoundary path which handles prefixes.
    """
    dropped: set[int] = set()
    previous_letter = ""
    previous_is_word_start_alef = False
    for position, item in enumerate(items):
        char = str(item.get("char", "")) if isinstance(item, dict) else ""
        if not char.strip():
            previous_letter = " "
            previous_is_word_start_alef = False
            continue
        if char == "ل" and previous_is_word_start_alef:
            following = next(
                (str(later.get("char", "")) for later in items[position + 1:]
                 if isinstance(later, dict) and str(later.get("char", "")).strip()),
                "",
            )
            if following and following in _SUN_LETTERS:
                dropped.add(position)
                previous_letter = char
                previous_is_word_start_alef = False
                continue
        previous_is_word_start_alef = previous_letter in ("", " ") and char == "ا"
        previous_letter = char
    return dropped


def build_arabic_character_viseme_timeline(char_segments, *, merge_gap_ms: float = 18.0) -> list[dict]:
    """Convert WhisperX grapheme timestamps (seconds) to Oculus visemes (milliseconds).

    A visible short-vowel mark, when present in WhisperX's character text, gets
    the final 34% of that grapheme interval. Word-initial «ال» + sun letter
    assimilates: the article's ل event is dropped so the sun letter covers the
    gemination. Unmarked text remains a consonant-level approximation; it is
    not silently treated as phoneme-perfect Arabic.
    """
    import math

    dropped = _article_assimilation_dropped(char_segments or [])
    events = []
    for position, item in enumerate(char_segments or []):
        if position in dropped:
            continue
        if not isinstance(item, dict):
            continue
        try:
            start = float(item.get("start"))
            end = float(item.get("end"))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            continue
        sequence = _arabic_grapheme_visemes(item.get("char", ""))
        if not sequence:
            continue
        start_ms = round(start * 1000.0, 2)
        end_ms = round(end * 1000.0, 2)
        if len(sequence) == 1:
            events.append({"start_ms": start_ms, "end_ms": end_ms, "viseme": sequence[0]})
            continue
        split_ms = round(start_ms + (end_ms - start_ms) * 0.66, 2)
        if split_ms <= start_ms or split_ms >= end_ms:
            events.append({"start_ms": start_ms, "end_ms": end_ms, "viseme": sequence[0]})
            continue
        events.append({"start_ms": start_ms, "end_ms": split_ms, "viseme": sequence[0]})
        events.append({"start_ms": split_ms, "end_ms": end_ms, "viseme": sequence[1]})

    events.sort(key=lambda row: (row["start_ms"], row["end_ms"]))
    merged = []
    try:
        gap_limit = max(0.0, float(merge_gap_ms))
        if not math.isfinite(gap_limit):
            gap_limit = 18.0
    except (TypeError, ValueError):
        gap_limit = 18.0
    for event in events:
        if (merged and merged[-1]["viseme"] == event["viseme"]
                and event["start_ms"] <= merged[-1]["end_ms"] + gap_limit):
            merged[-1]["end_ms"] = max(merged[-1]["end_ms"], event["end_ms"])
        else:
            merged.append(dict(event))
    return merged


def align_arabic_tts_file(audio_path: str, transcript: str, *,
                          max_chars: int = 900, max_audio_seconds: float = 45.0) -> list[dict]:
    """Lazy, CPU-only WhisperX Arabic alignment from a locally cached model.

    No model weights or NLTK data are downloaded. Errors are raised so the caller
    can keep the existing Edge-TTS WordBoundary timeline as a graceful fallback.
    """
    from pathlib import Path
    import inspect

    text = str(transcript or "").strip()
    audio_file = Path(str(audio_path or "")).expanduser()
    if not text or len(text) > max(1, int(max_chars)):
        raise ValueError("نص محاذاة العربية فارغ أو أطول من الحد المسموح.")
    if not audio_file.is_file() or audio_file.stat().st_size < 1024:
        raise ValueError("ملف صوت محاذاة العربية غير موجود أو غير صالح.")

    try:
        import nltk
        from whisperx.alignment import align, load_align_model
        from whisperx.audio import load_audio
    except ImportError as error:
        raise RuntimeError("محاذاة العربية تحتاج تثبيت WhisperX الاختياري.") from error

    # Current WhisperX alignment uses the English Punkt splitter as the fallback
    # for Arabic. Check the local data first because align() may otherwise download it.
    try:
        nltk.data.find("tokenizers/punkt_tab/english.pickle")
        punkt_available = True
    except LookupError:
        punkt_available = False
    if not punkt_available:
        raise RuntimeError(
            "ملف NLTK Punkt المحلي غير موجود؛ ثبّته يدويًا قبل المحاذاة. لن يتم تنزيله تلقائيًا."
        )

    try:
        import numpy as np
        audio = np.asarray(load_audio(str(audio_file)), dtype="float32").reshape(-1)
    except Exception as error:
        raise RuntimeError(f"تعذر فك ملف الصوت لمحاذاة العربية: {type(error).__name__}") from error
    if audio.size < SAMPLE_RATE // 4:
        raise ValueError("ملف الصوت أقصر من الحد الأدنى للمحاذاة.")
    duration = float(audio.size) / float(SAMPLE_RATE)
    if duration > max(1.0, float(max_audio_seconds)):
        raise ValueError("ملف الصوت أطول من الحد المسموح للمحاذاة الاختيارية.")

    global _ARABIC_ALIGN_MODEL, _ARABIC_ALIGN_METADATA, _ARABIC_ALIGN_FUNCTION
    with _ARABIC_ALIGN_LOCK:
        if _ARABIC_ALIGN_MODEL is None:
            if "model_cache_only" not in inspect.signature(load_align_model).parameters:
                raise RuntimeError(
                    "إصدار WhisperX لا يدعم التحميل المحلي الإجباري؛ حدّث WhisperX قبل تفعيل المحاذاة."
                )
            configured_dir = os.getenv("LOKY_WHISPERX_ALIGN_MODEL_DIR", "").strip()
            model_dir = None
            if configured_dir:
                model_dir_path = Path(configured_dir).expanduser().resolve()
                if not model_dir_path.is_dir():
                    raise RuntimeError("مسار LOKY_WHISPERX_ALIGN_MODEL_DIR غير موجود.")
                model_dir = str(model_dir_path)
            try:
                _ARABIC_ALIGN_MODEL, _ARABIC_ALIGN_METADATA = load_align_model(
                    language_code="ar",
                    device="cpu",
                    model_dir=model_dir,
                    model_cache_only=True,
                )
            except Exception as error:
                _ARABIC_ALIGN_MODEL = None
                _ARABIC_ALIGN_METADATA = None
                raise RuntimeError(
                    "نموذج المحاذاة العربي غير موجود في الكاش المحلي أو تعذر تحميله. لم أحاول تنزيله."
                ) from error
            _ARABIC_ALIGN_FUNCTION = align

        try:
            aligned = _ARABIC_ALIGN_FUNCTION(
                [{"start": 0.0, "end": duration, "text": text}],
                _ARABIC_ALIGN_MODEL,
                _ARABIC_ALIGN_METADATA,
                audio,
                "cpu",
                return_char_alignments=True,
                print_progress=False,
            )
            segments = aligned.get("segments", []) if isinstance(aligned, dict) else []
            chars = segments[0].get("chars", []) if segments else []
            return build_arabic_character_viseme_timeline(chars)
        finally:
            # Free the relatively large CTC model after each utterance on low-RAM
            # devices. Set LOKY_WHISPERX_KEEP_MODEL=1 to retain it for repeated use.
            if os.getenv("LOKY_WHISPERX_KEEP_MODEL", "0").strip().lower() not in {"1", "true", "yes"}:
                _ARABIC_ALIGN_MODEL = None
                _ARABIC_ALIGN_METADATA = None
                _ARABIC_ALIGN_FUNCTION = None
                try:
                    import gc
                    gc.collect()
                except Exception:
                    pass
