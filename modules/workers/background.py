# -*- coding: utf-8 -*-
"""عمال الخلفية (QThread) — مستخرجة من main.py (المرحلة الثالثة، دفعة 1).

القواعد:
- الكود منقول حرفيًا: نفس الإشارات والتوقيت والسلوك — لا Base مشروطة ولا تغيير
  دورة حياة (خطة التطوير §1.1-3).
- الاعتماديات على حالة تشغيل main.py (MODEL_ROUTER، LOK، WEB،...) تُربط **متأخرًا**
  عبر bind() عند نهاية إقلاع main.py — العمال لا يشتغلون إلا بعد اكتمال الإقلاع،
  فالربط القيمي يعطي نفس السلوك تمامًا.
- REQUIRED هو العقد المعلن: main.py ملزم بربط كل اسم فيه، ويثبّت ذلك
  tests/test_workers_extraction.py (يشمل حارس إعادة التعيين لمنع قيم بالية).
- ما تربطه main.py بنفسه (مكتبة قياسية + PySide6) يستورد هنا مباشرة.
"""
from __future__ import annotations

import base64
import io
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, Signal

REQUIRED = (
    'ACCURACY',
    'AGENT_ORCHESTRATOR',
    'AgentError',
    'AudioStudioError',
    'BASE_DIR',
    'ComputerAgent',
    'ControlSessionReplayer',
    'DEFAULT_VOICE',
    'GeminiVision',
    'LOK',
    'LINK',
    'LocalVision',
    'MEDIA_STUDY',
    'MODEL_ROUTER',
    'MediaStudyError',
    'MediaStudyTools',
    'PARTIAL_FEATURES',
    'PODCAST_SYSTEM_PROMPT',
    'PREDICTION',
    'PyAutoGuiDriver',
    'STUDY_SUITE',
    'SelfImprovementEngine',
    'StudySuite',
    'THINKING',
    'THINKING_ENABLED',
    'ToolAgent',
    'WEB',
    '_agent_route',
    '_cc_launch_app',
    '_grant_agent_permission',
    '_luna_model_complete',
    '_luna_model_complete_with_info',
    '_luna_model_is_ready',
    'build_podcast_script',
    'capture_control_screen',
    'change_speed',
    'change_volume',
    'classify_request',
    'clean_facts',
    'concat_wav',
    'describe_audio_result',
    'describe_podcast',
    'diagnose_control_failure',
    'format_eval_report',
    'format_thinking',
    'is_prediction_request',
    'normalize_volume',
    'persona_speech_speed',
    'record_utterance',
    'run_eval',
    'save_eval_history',
    'save_srt',
    'script_text',
    'sd',
    'speaker_id_from_name',
    'synthesize_podcast',
    'trim_audio',
    'voicetut_checkpoint_status',
    'warm_up_asr',
    'whisper_transcribe',
)

def bind(**services) -> None:
    """ربط خدمات التشغيل من main.py — يُستدعى مرة عند نهاية الإقلاع.

    يرفض الربط الناقص (NameError متأخر داخل خيط خلفية صعب التشخيص) ويرفض
    الربط بمفاتيح غير معلنة في REQUIRED (لا حالة خفية غير موثقة).
    """
    missing = [name for name in REQUIRED if name not in services]
    if missing:
        raise RuntimeError('ربط عمال الخلفية ناقص: ' + ', '.join(missing))
    extra = [name for name in services if name not in REQUIRED]
    if extra:
        raise RuntimeError('ربط عمال الخلفية بأسماء غير معلنة: ' + ', '.join(extra))
    for name, value in services.items():
        globals()[name] = value


def bound() -> tuple[str, ...]:
    """الأسماء المربوطة فعليًا — للتشخيص والاختبار."""
    return tuple(name for name in REQUIRED if name in globals())


class AIWorker(QThread):
    answer_ready = Signal(str, list)
    error_ready = Signal(str)
    delta_ready = Signal(str)
    stream_reset = Signal()

    def __init__(self, messages, user_message, current_facts, web_fn=None,
                 mode_guidance="", mode_label=""):
        super().__init__()
        self.messages = messages
        self.user_message = user_message
        self.current_facts = current_facts
        self.web_fn = web_fn  # دالة تعيد (سياق_إنترنت, مصادر) وتعمل هنا خارج خيط الواجهة
        self.mode_guidance = str(mode_guidance or "")
        self.mode_label = str(mode_label or "")

    def extract_memories(self, client=None):
        prompt = f'''حدّث ذاكرة المستخدم مع الاحتفاظ بالمعلومات الصحيحة القديمة، واستبدال ما صححه بوضوح، وإضافة الحقائق المهمة المستقرة فقط عن المستخدم نفسه (اسمه، شغله، دراسته، اهتماماته، تفضيلاته، مشاريعه). ممنوع تحفظ أي معلومة عن المساعد أو النموذج أو قدراته أو حدوده، وممنوع تحفظ معلومات عامة عن العالم. لا تخمّن ولا تحفظ كلمات مرور أو مفاتيح API أو بيانات مالية أو عناوين دقيقة أو أرقام هاتف أو معلومات صحية حساسة. أخرج JSON فقط بالشكل {{"facts": ["..."]}}.
الذاكرة الحالية: {json.dumps(self.current_facts, ensure_ascii=False)}
رسالة المستخدم: {self.user_message}'''
        try:
            content = _luna_model_complete(
                [{'role': 'system', 'content': 'أخرج JSON صالحاً فقط.'},
                 {'role': 'user', 'content': prompt}],
                temperature=0, max_tokens=1200, purpose='memory')
            a, b = content.find('{'), content.rfind('}')
            if a < 0 or b < a:
                return self.current_facts
            facts = json.loads(content[a:b+1]).get('facts', [])
            if not isinstance(facts, list):
                return self.current_facts
            blocked = [r'password', r'api[_ -]?key', r'كلمة المرور', r'كلمة السر',
                       r'مفتاح api', r'رقم البطاقة', r'رقم الحساب', r'عنوان المنزل',
                       r'رقم الهاتف', r'مرض', r'تشخيص طبي', r'دواء']
            safe = []
            for fact in facts:
                if not isinstance(fact, str):
                    continue
                fact = fact.strip()
                if not fact or len(fact) > 250 or any(re.search(p, fact, re.I) for p in blocked):
                    continue
                if fact not in safe:
                    safe.append(fact)
            return clean_facts(safe)[:200]
        except Exception:
            return self.current_facts

    def run(self):
        try:
            if not _luna_model_is_ready('chat'):
                raise RuntimeError(
                    f'المزود النشط ({MODEL_ROUTER.provider}) يحتاج مفتاحاً في متغير البيئة {MODEL_ROUTER.api_key_env}.'
                )
            messages, web_sources = list(self.messages), []
            # Mode guidance is request-scoped: it is never written back to chat history
            # and cannot grant tools or permissions.
            if self.mode_guidance and messages and messages[-1].get('role') == 'user':
                mode_note = (
                    f"\n\n[LUNA AUTO MODE: {self.mode_label}]\n"
                    + self.mode_guidance
                )
                messages[-1] = {
                    **messages[-1],
                    'content': str(messages[-1].get('content', '')) + mode_note,
                }
            if self.web_fn is not None:
                try:
                    web_block, web_sources = self.web_fn()
                except Exception:
                    web_block, web_sources = '', []
                if web_block:  # السياق يُضاف لنسخة الطلب فقط مع الحفاظ على توجيه الوضع التلقائي
                    messages = list(messages)
                    messages[-1] = {**messages[-1], 'content': str(messages[-1]['content']) + '\n\n' + web_block}

            def _single_shot() -> str:
                completion = _luna_model_complete_with_info(
                    messages,
                    temperature=0.7,
                    max_tokens=1536,
                    purpose='chat',
                    on_delta=self.delta_ready.emit,
                    on_reset=self.stream_reset.emit,
                )
                single = completion['text']
                if completion.get('fallback_used'):
                    provider_names = {
                        'gemini': 'Gemini', 'openai': 'OpenAI', 'anthropic': 'Anthropic',
                        'ollama': 'Ollama', 'groq': 'Groq', 'deepseek': 'DeepSeek',
                        'mistral': 'Mistral', 'nvidia': 'NVIDIA NIM', 'qwen': 'Qwen',
                    }
                    provider_label = provider_names.get(completion.get('provider'), completion.get('provider'))
                    single = f'↪️ تعذّر استخدام {provider_names.get(completion.get("primary_provider"), completion.get("primary_provider"))}؛ أكملت الرد تلقائيًا عبر {provider_label}.\n\n' + single
                if web_sources:
                    single += '\n\n🌐 مصادر من الإنترنت:\n' + '\n'.join(web_sources[:4])
                return single

            answer = None
            request_text = str(self.user_message or '').strip()
            _cls = classify_request(request_text)
            _is_prediction = is_prediction_request(request_text)

            if _is_prediction:
                try:
                    _prediction_context = '\n\n'.join(
                        str(item.get('content', '')) for item in messages[-8:]
                        if isinstance(item, dict) and item.get('role') in ('user', 'assistant')
                    )
                    answer = PREDICTION.predict(
                        request_text, context=_prediction_context,
                        sources=[str(source) for source in web_sources],
                    )
                    LOK.audit('prediction_used', {
                        'kind': _cls.kind, 'sources': len(web_sources),
                    })
                except Exception as _prediction_error:
                    LOK.audit('prediction_fallback', {'error': str(_prediction_error)[:200]})
                    answer = None

            if answer is None and THINKING_ENABLED and request_text:
                if _cls.complexity in ('moderate', 'complex'):
                    try:
                        _system_context = str(messages[0].get('content', '')) if messages and isinstance(messages[0], dict) else ''
                        _result = THINKING.think(request_text, context=_system_context,
                                                 sources=[str(source) for source in web_sources])
                        answer = format_thinking(_result)
                        if web_sources:
                            answer += '\n\n🌐 مصادر من الإنترنت:\n' + '\n'.join(web_sources[:4])
                        LOK.audit('thinking_used', {'complexity': _cls.complexity, 'kind': _cls.kind,
                                                    'calls': _result.calls, 'confidence': _result.confidence,
                                                    'grounding_issues': _result.grounding_issues_count, 'sources': _result.sources_count})
                    except Exception as _thinking_error:
                        LOK.audit('thinking_fallback', {'error': str(_thinking_error)[:200]})
                        answer = None
            if answer is None:
                answer = _single_shot()

            # Accuracy checks are automatic for factual, mathematical, coding,
            # decision, sourced, complex, and prediction answers. Creative/chat
            # turns stay on the fast path.
            _verify_needed = (
                _is_prediction
                or _cls.kind in ('math', 'code', 'factual', 'decision')
                or _cls.complexity in ('moderate', 'complex')
                or bool(web_sources)
            )
            if _verify_needed and request_text and answer:
                try:
                    _last_user_content = str(messages[-1].get('content', '')) if messages else ''
                    _marker = '[نتائج بحث إنترنت حديثة'
                    _evidence = (
                        _last_user_content[_last_user_content.find(_marker):]
                        if _marker in _last_user_content else ''
                    )
                    ACCURACY.independent.active_provider = MODEL_ROUTER.provider
                    answer, _quality_report = ACCURACY.verify(
                        request_text, answer, evidence=_evidence,
                        sources=[str(source) for source in web_sources],
                        kind='prediction' if _is_prediction else _cls.kind,
                        allow_correction=True,
                    )
                    _important_issues = [
                        item.get('message', '') for item in _quality_report.get('issues', [])
                        if item.get('level') in ('error', 'warning') and item.get('message')
                    ]
                    if _quality_report.get('corrected'):
                        answer += '\n\n🔎 راجعت LUNA الإجابة وصححت ما تعارض مع الأدلة المتاحة.'
                    if _important_issues:
                        answer += '\n\n🔎 ملاحظات مراجعة LUNA:\n' + '\n'.join(
                            f'• {item}' for item in _important_issues[:4]
                        )
                    LOK.audit('accuracy_review', {
                        'kind': 'prediction' if _is_prediction else _cls.kind,
                        'verified_with_evidence': bool(_evidence),
                        'confidence_estimate': _quality_report.get('estimated_confidence'),
                        'issues': len(_quality_report.get('issues', [])),
                        'corrected': bool(_quality_report.get('corrected')),
                    })
                except Exception as _accuracy_error:
                    LOK.audit('accuracy_review_failed', {'error': str(_accuracy_error)[:240]})
            # Memory extraction used to make a second full model request after every
            # answer, noticeably delaying the chat. Run it only on explicit remember requests.
            remember_intent = any(token in self.user_message.lower() for token in (
                'افتكر', 'افتكرلي', 'احفظ', 'سجل في الذاكرة', 'خلي بالك', 'remember', 'save this'
            ))
            facts = self.extract_memories() if remember_intent else self.current_facts
            self.answer_ready.emit(answer or 'لم يصل رد.', facts)
        except Exception as e:
            self.error_ready.emit(str(e))


class VisionAttachmentWorker(QThread):
    """Analyze image/video attachments through the capability-aware ModelRouter."""

    result_ready = Signal(str)
    MAX_SOURCE_BYTES = 100 * 1024 * 1024
    MAX_IMAGE_BYTES = 4 * 1024 * 1024
    MAX_VIDEO_FRAMES = 3
    SUPPORTED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp"}
    IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif"}
    VIDEO_EXTENSIONS = {".mp4", ".mkv", ".mov", ".avi", ".webm"}

    def __init__(self, image_paths, question, system_prompt=None):
        super().__init__()
        self.image_paths = list(image_paths)
        self.question = str(question or "")
        self.system_prompt = system_prompt  # شخصية الصاحب + سياق المحادثة

    @classmethod
    def _encode_image(cls, path):
        """Return one Gemini-compatible inline image, resizing/compressing when needed."""
        source = Path(path).expanduser()
        if not source.is_file():
            raise FileNotFoundError(f"الملف المرئي غير موجود: {source.name}")
        size = source.stat().st_size
        if size <= 0:
            raise ValueError(f"الملف المرئي فارغ: {source.name}")
        if size > cls.MAX_SOURCE_BYTES:
            raise ValueError(f"حجم {source.name} يتجاوز الحد المحلي 100 ميجابايت.")

        mime = mimetypes.guess_type(source.name)[0] or ""
        if mime in cls.SUPPORTED_IMAGE_MIMES and size <= cls.MAX_IMAGE_BYTES:
            raw = source.read_bytes()
            return {"mime": mime, "data": base64.b64encode(raw).decode("ascii")}

        try:
            from PIL import Image
        except ImportError as exc:
            raise RuntimeError(
                f"الصورة {source.name} تحتاج Pillow للتحويل أو الضغط قبل إرسالها."
            ) from exc

        resampling = getattr(getattr(Image, "Resampling", Image), "LANCZOS", 1)
        last_size = 0
        try:
            with Image.open(source) as opened:
                opened.seek(0)  # GIF: use the first frame, never expand an animation.
                converted = opened.convert("RGB")
                for dimension, quality in ((1800, 82), (1500, 76), (1200, 68), (1000, 60)):
                    candidate = converted.copy()
                    candidate.thumbnail((dimension, dimension), resampling)
                    buffer = io.BytesIO()
                    candidate.save(buffer, format="JPEG", quality=quality, optimize=True)
                    raw = buffer.getvalue()
                    last_size = len(raw)
                    if raw and last_size <= cls.MAX_IMAGE_BYTES:
                        return {
                            "mime": "image/jpeg",
                            "data": base64.b64encode(raw).decode("ascii"),
                        }
        except Exception as exc:
            raise ValueError(f"تعذر تجهيز الصورة {source.name}: {type(exc).__name__}.") from exc
        raise ValueError(
            f"تعذر ضغط {source.name} إلى حد الصورة الآمن ({cls.MAX_IMAGE_BYTES // 1048576} ميجابايت؛ "
            f"الحجم بعد الضغط {last_size // 1048576} ميجابايت)."
        )

    @classmethod
    def _prepare_video(cls, source):
        """Extract up to three representative still frames without uploading the video itself."""
        ffmpeg = shutil.which("ffmpeg")
        ffprobe = shutil.which("ffprobe")
        if not ffmpeg or not ffprobe:
            raise RuntimeError("تحليل الفيديو يحتاج FFmpeg وFFprobe مضافين إلى PATH.")
        probe = subprocess.run(
            [
                ffprobe, "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(source),
            ],
            capture_output=True, text=True, timeout=20, shell=False,
        )
        if probe.returncode != 0:
            raise ValueError("تعذر قراءة مدة الفيديو.")
        try:
            duration = float(probe.stdout.strip())
        except (TypeError, ValueError) as exc:
            raise ValueError("تعذر تحديد مدة الفيديو.") from exc
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("مدة الفيديو غير صالحة.")

        images = []
        with tempfile.TemporaryDirectory(prefix="veio_vision_frames_") as temp_dir:
            frame_dir = Path(temp_dir)
            for index, fraction in enumerate((0.1, 0.5, 0.9)[:cls.MAX_VIDEO_FRAMES], 1):
                frame = frame_dir / f"frame_{index}.jpg"
                stamp = max(0.0, min(duration - 0.05, duration * fraction))
                result = subprocess.run(
                    [
                        ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", str(stamp),
                        "-i", str(source), "-frames:v", "1", "-vf", "scale=1600:-2",
                        "-q:v", "5", str(frame),
                    ],
                    capture_output=True, timeout=30, shell=False,
                )
                if result.returncode == 0 and frame.is_file() and frame.stat().st_size:
                    images.append(cls._encode_image(frame))
        if not images:
            raise ValueError("لم أتمكن من استخراج إطارات صالحة من الفيديو.")
        return images

    @classmethod
    def prepare_media(cls, path):
        """Prepare image bytes or sampled video frames for the current vision adapter."""
        source = Path(path).expanduser()
        suffix = source.suffix.lower()
        if suffix in cls.IMAGE_EXTENSIONS:
            return [cls._encode_image(source)]
        if suffix in cls.VIDEO_EXTENSIONS:
            if not source.is_file():
                raise FileNotFoundError(f"الملف المرئي غير موجود: {source.name}")
            if source.stat().st_size > cls.MAX_SOURCE_BYTES:
                raise ValueError("حجم الفيديو يتجاوز الحد المحلي 100 ميجابايت.")
            return cls._prepare_video(source)
        raise ValueError("صيغة الرؤية غير مدعومة. المدعوم: JPG/PNG/WEBP/BMP/TIFF/GIF وMP4/MKV/MOV/AVI/WEBM.")

    def build_messages(self, path):
        images = self.prepare_media(path)
        prompt = self.question + f"\n\nالملف المرئي المرفق: {Path(path).name}"
        if Path(path).suffix.lower() in self.VIDEO_EXTENSIONS:
            prompt += (
                "\nملاحظة مهمة: هذا فيديو، والتحليل هنا يعتمد على لقطات ثابتة تقريبية "
                "من أجزاء الفيديو فقط؛ لا يشمل الصوت ولا كل الإطارات."
            )
        messages = []
        if self.system_prompt:
            messages.append({"role": "system", "content": str(self.system_prompt)[:6000]})
        messages.append({"role": "user", "content": prompt, "images": images})
        return messages

    def run(self):
        results = []
        for path in self.image_paths:
            if self.isInterruptionRequested():
                return
            try:
                # This wrapper reapplies the live privacy-mode decision at request time.
                # ModelRouter filters image requests to adapters that really implement vision.
                completion = _luna_model_complete_with_info(
                    self.build_messages(path),
                    temperature=0.2,
                    max_tokens=1200,
                    purpose="chat",
                )
                answer = str(completion.get("text") or "").strip() or "لم يرجع نموذج الرؤية وصفًا."
            except Exception as exc:
                answer = f"تعذر تحليل {Path(path).name}: {type(exc).__name__}: {str(exc)[:240]}"
            results.append(f"**{Path(path).name}**\n{answer}")
        self.result_ready.emit("\n\n".join(results) if results else "لم أجد ملفًا مرئيًا صالحًا للتحليل.")


class WebCommandWorker(QThread):
    """ينفذ أوامر الإنترنت (بحث/قراءة/بحث عميق) بعيدًا عن خيط الواجهة."""
    result_ready = Signal(str)

    def __init__(self, command):
        super().__init__()
        self.command = command

    def run(self):
        try:
            text = WEB.execute(self.command)
        except Exception as error:
            text = f'⚠️ تعذر تنفيذ أمر الإنترنت: {error}'
        if not self.isInterruptionRequested():
            self.result_ready.emit(text)


class MediaStudyWorker(QThread):
    """تشغيل توليد الصور وتفريغ الفيديو وإنشاء ملفات الدراسة بعيدًا عن الواجهة."""
    result_ready = Signal(str)
    error_ready = Signal(str)

    def __init__(self, mode: str, payload: dict):
        super().__init__()
        self.mode = str(mode)
        self.payload = dict(payload or {})

    @staticmethod
    def _link(path, label):
        target = Path(path).resolve()
        return f"[[LOKY_LINK|{label}|{target.as_uri()}]]"

    @staticmethod
    def _ensure_source(study_suite, media_tools, payload):
        """Import an attached source, or reuse the most recently saved study source."""
        name = str(payload.get('name') or 'مادة دراسية')
        body = str(payload.get('text') or '').strip()
        source_path = str(payload.get('path') or '')
        if not body and source_path:
            body = media_tools.read_study_document(source_path)
        if len(body) >= 20:
            # Reuse an unchanged import to avoid filling the study library with duplicates.
            for metadata in reversed(study_suite.list_sources()):
                existing = study_suite.get_source(metadata.get('id', ''))
                if not existing or existing.get('text') != body:
                    continue
                same_path = bool(source_path) and str(existing.get('path') or '') == source_path
                same_unsaved_note = not source_path and existing.get('name') == name
                if same_path or same_unsaved_note:
                    if payload.get('notebook_id'):
                        study_suite.add_source_to_notebook(str(payload['notebook_id']), existing.get('id', ''))
                    return {k: v for k, v in existing.items() if k != 'text'}
            kind = Path(source_path).suffix.lower().lstrip('.') or 'document'
            item = study_suite.import_source(name, body, path=source_path, source_type=kind,
                                             subject=str(payload.get('subject') or ''),
                                             notebook_id=str(payload.get('notebook_id') or ''))
            if payload.get('notebook_id'):
                study_suite.add_source_to_notebook(str(payload['notebook_id']), item.get('id', ''))
            return item
        sources = study_suite.list_sources()
        if sources:
            existing = study_suite.get_source(sources[-1]['id'])
            if existing:
                return {k: v for k, v in existing.items() if k != 'text'}
        raise MediaStudyError('أرفق ملفًا أو أضف مادة إلى مكتبة الدراسة أولًا.')

    def run(self):
        try:
            local_only = bool(self.payload.get('privacy_local_only')) and MODEL_ROUTER.provider != 'ollama'
            study_suite = StudySuite(BASE_DIR, llm=None) if local_only else STUDY_SUITE
            media_tools = MediaStudyTools(BASE_DIR, llm=None) if local_only else MEDIA_STUDY
            if local_only:
                media_tools.auto_images_enabled = False  # الخصوصية: لا توليد صور سحابي
            if self.mode == 'image':
                if self.payload.get('privacy_local_only'):
                    raise MediaStudyError('وضع الخصوصية الخاص يمنع إرسال وصف الصورة إلى خدمة توليد سحابية.')
                prompt = self.payload.get('prompt', '')
                paths = media_tools.generate_images(prompt, count=self.payload.get('count', 1), provider=self.payload.get('provider'))
                path = paths[0]
                result = '🖼️ تم إنشاء الصورة وحفظها داخل مجلد generated_media.\n' + self._link(path, 'فتح الصورة')
                result += '\n[[LOKY_IMAGE|' + Path(path).resolve().as_uri() + ']]'
                _notice = media_tools.vendor_notice()
                if _notice:
                    result += '\n' + _notice
                _lp = getattr(media_tools, 'last_image_prompt', '')
                if _lp and _lp.strip() != str(self.payload.get('prompt', '')).strip():
                    result += '\n\nالوصف المحسّن اللي اتبعت للموديل:\n' + _lp[:900]
            elif self.mode == 'video_summary':
                source = self.payload.get('source', '')
                transcript, language = media_tools.transcribe_video(source, self.payload.get('language', 'auto'))
                title = self.payload.get('title') or (Path(source).stem if not str(source).startswith('http') else 'محاضرة من الإنترنت')
                summary = media_tools.summarize_transcript(transcript, title)
                stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                transcript_path = media_tools.output_dir / f'transcript_{stamp}.txt'
                transcript_path.write_text(transcript, encoding='utf-8')
                pdf = media_tools.create_content_pdf(f'ملخص_{title}', summary + '\n\nاللغة المكتشفة: ' + language)
                srt_line = ''
                try:
                    srt_path = save_srt(transcript, media_tools.output_dir, title=f'subtitles_{title}')
                    srt_line = '\n🎬 ' + self._link(srt_path, 'فتح ملف الترجمة SRT')
                except AudioStudioError:
                    srt_line = ''
                result = ('## ملخص المحاضرة\n' + summary + '\n\n' +
                          '📄 ' + self._link(pdf, 'فتح ملخص PDF') + '\n' +
                          '📝 ' + self._link(transcript_path, 'فتح التفريغ النصي الكامل') + srt_line)
            elif self.mode == 'exam':
                source_name = self.payload.get('name') or 'مادة دراسية'
                source_text = str(self.payload.get('text', '')).strip()
                source_path = str(self.payload.get('path', '') or '')
                if not source_text and source_path and Path(source_path).suffix.lower() in {'.mp3','.wav','.m4a','.mp4','.mkv','.mov','.webm'}:
                    source_text, _lang = media_tools.transcribe_video(source_path)
                elif not source_text and source_path:
                    source_text = media_tools.read_study_document(source_path)
                if len(source_text) < 40:
                    # Reuse the last source explicitly saved in the study library, if present.
                    sources = study_suite.list_sources()
                    if sources:
                        last = study_suite.get_source(sources[-1]['id'])
                        if last:
                            source_name, source_text = last['name'], last['text']
                if len(source_text) < 40:
                    raise MediaStudyError('أرفق PDF أو مستندًا نصيًا أولًا، أو أضف مصدرًا لمكتبة الدراسة.')
                source = self._ensure_source(study_suite, media_tools,
                                              {'name': source_name, 'text': source_text, 'path': source_path})
                quiz = study_suite.generate_quiz(source['id'], count=int(self.payload.get('count', 12)),
                                                  difficulty=self.payload.get('difficulty', 'متوسط'),
                                                  question_types=self.payload.get('question_types') or ['mcq'],
                                                  quiz_kind=self.payload.get('quiz_kind', 'practice'))
                exam_pdf, key_pdf = media_tools.create_exam_pdfs(source_name, quiz)
                preview = []
                type_labels = {'mcq': 'اختيار من متعدد', 'multi_select': 'اختر كل الصحيح',
                               'true_false': 'صح/خطأ', 'fill_blank': 'أكمل', 'short_answer': 'سؤال قصير',
                               'ordering': 'ترتيب', 'matching': 'توصيل'}
                for i, q in enumerate(quiz.get('questions', [])[:8], 1):
                    preview.append(f"{i}. [{type_labels.get(q.get('type', 'mcq'), q.get('type'))}] {q.get('question','')}")
                    for j, option in enumerate(q.get('options', [])):
                        label = 'أبجدوهـ'[j] if j < 6 else str(j + 1)
                        preview.append(f"   {label}) {option}")
                    if q.get('type') == 'true_false': preview.append('   (اكتب صح أو خطأ)')
                    if q.get('type') == 'ordering':
                        items, order = q.get('items', []), q.get('display_order', [])
                        preview.append('   ' + ' | '.join(f"{k}) {items[d]}" for k, d in enumerate(order, 1) if d < len(items)))
                        preview.append('   (اكتب ترتيبك بأرقام البنود: مثل 3+1+2)')
                    if q.get('type') == 'matching':
                        preview += [f"   {k}) {left}" for k, left in enumerate(q.get('lefts', []), 1)]
                        rights = q.get('rights', [])
                        if rights:
                            preview.append('   العمود الثاني: ' + ' | '.join(f"{k}) {r}" for k, r in enumerate(rights, 1)))
                        preview.append('   (اكتب أرقام المواضقات بترتيب العمود الأول: مثل 2+1+3)')
                result = (f"## امتحان جديد من: {source_name}\nمعرّف الاختبار: `{quiz['id']}`\n" +
                          f"عدد الأسئلة: {len(quiz.get('questions', []))}\nالأنواع: {', '.join(quiz.get('question_types', []))}\n\n" + '\n'.join(preview) +
                          ('\n…' if len(quiz.get('questions', [])) > 8 else '') + '\n\n' +
                          '📄 ' + self._link(exam_pdf, 'فتح ورقة الامتحان') + '\n' +
                          '🔐 ' + self._link(key_pdf, 'فتح مفتاح الإجابة') + '\n\n' +
                          f"للتصحيح اكتب: صحح الاختبار {quiz['id']}: 1=ب; 2=أ+ج; 3=صح; 4=مصطلح; 5=إجابة قصيرة. "
                          f"أسئلة الترتيب والتوصيل بأرقام البنود بالترتيب: مثل 6=3+1+2. "
                          f"الأسئلة القصيرة تعرض للمراجعة ولا تُصحح آليًا بطريقة تخمين.")
            elif self.mode == 'grade':
                quiz_id = str(self.payload.get('quiz_id', '')).strip()
                answers = self.payload.get('answers', [])
                grade = study_suite.grade_quiz(quiz_id, answers)
                result = (f"## نتيجة الاختبار\nالدرجة: {grade['score']} من {grade['auto_graded']} "
                          f"({grade['percent'] if grade['percent'] is not None else '—'}%)\n" 
                          f"إجمالي الأسئلة: {grade['total']}\n\n" +
                          '\n'.join(f"{'✅' if d.get('correct') else '❌' if d.get('correct') is False else '📝'} {d['question']}\n"
                                     f"الإجابة الصحيحة: {d.get('correct_answer', d.get('sample_answer','تحتاج مراجعة'))}\n"
                                     f"{d.get('explanation','')}" for d in grade['details']))
            elif self.mode == 'study_summary':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                summary = study_suite.summarize(source['id'], style=self.payload.get('style', 'مذاكرة'))
                pdf = media_tools.create_content_pdf('ملخص_' + source.get('name', 'المادة'), summary)
                result = (f"## ملخص: {source.get('name','المادة')}\n" + summary +
                          '\n\n📄 ' + self._link(pdf, 'فتح ملخص PDF'))
            elif self.mode == 'notes':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                notes = study_suite.make_cornell_notes(source['id'])
                cues = notes.get('cues', [])
                body = 'أسئلة ومفاتيح: \n' + '\n'.join('• ' + str(x) for x in cues)
                body += '\n\nالملاحظات: \n' + '\n'.join('• ' + str(x) for x in notes.get('notes', []))
                body += '\n\nالخلاصة: \n' + str(notes.get('summary', ''))
                pdf = media_tools.create_content_pdf('ملاحظات_Cornell_' + source.get('name', 'المادة'), body)
                result = ('## ملاحظات Cornell — ' + source.get('name', 'المادة') + '\n' + body +
                          '\n\n📄 ' + self._link(pdf, 'فتح ملاحظات PDF'))
            elif self.mode == 'flashcards':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                cards = study_suite.generate_flashcards(source['id'], count=int(self.payload.get('count', 12)))
                sections = [(f"بطاقة {i}", f"السؤال: {card.get('question','')}\nالإجابة: {card.get('answer','')}\nالصعوبة: {card.get('difficulty','متوسط')}\nالمعرّف: {card.get('id','')}")
                            for i, card in enumerate(cards, 1)]
                pdf = media_tools.create_pdf(BASE_DIR, 'بطاقات_' + source.get('name', 'المادة'), sections)
                csv_path = study_suite.export_flashcards_csv(media_tools.output_dir / f"flashcards_{datetime.now():%Y%m%d_%H%M%S}.csv")
                preview = '\n\n'.join(f"**{i}. {c.get('question','')}**\nالإجابة: {c.get('answer','')}\nID: `{c.get('id','')}`" for i, c in enumerate(cards[:8], 1))
                result = (f"## بطاقات مراجعة: {source.get('name','المادة')}\nتم إنشاء {len(cards)} بطاقة وتسجيلها للمراجعة المتباعدة.\n\n" + preview +
                          '\n\n📄 ' + self._link(pdf, 'فتح البطاقات PDF') +
                          '\n📊 ' + self._link(csv_path, 'تصدير البطاقات CSV') +
                          '\n\nبعد مراجعة البطاقة اكتب: قيّم البطاقة <ID> <درجة من 0 إلى 5>.')
            elif self.mode == 'ask_sources':
                if self.payload.get('text'):
                    self._ensure_source(study_suite, media_tools, self.payload)
                answer = study_suite.ask_sources(self.payload.get('question', ''), notebook_id=self.payload.get('notebook_id'))
                result = '## إجابة من ملفاتك\n' + answer
            elif self.mode == 'search_history':
                rows = study_suite.search_history()
                if not rows:
                    result = ('## سجل بحثك\nالسجل فاضي لسه — كل بحث تعمله (اسأل من الملف أو ابحث) '
                              'يتسجل هنا على جهازك فقط، مع عدد النتائج والتاريخ.')
                else:
                    lines = []
                    for i, row in enumerate(rows[:20], 1):
                        scope = ' (داخل دفتر)' if row.get('notebook_id') else ''
                        lines.append(f"{i}. «{row.get('query', '')}» — {row.get('hits', 0)} نتيجة{scope} — {str(row.get('recorded_at', ''))[:16]}")
                    result = ('## سجل بحثك (محلي على جهازك)\n' + '\n'.join(lines) +
                              '\n\nلمسح السجل اكتب: امسح سجل البحث')
            elif self.mode == 'clear_search_history':
                study_suite.clear_search_history()
                result = '## سجل البحث\nتم مسح سجل البحث بالكامل من جهازك.'
            elif self.mode == 'mock_exam':
                mock = study_suite.create_mock_exam(subject=self.payload.get('subject', ''),
                                                    count=int(self.payload.get('count', 10)),
                                                    minutes=int(self.payload.get('minutes', 20)))
                preview = []
                for i, q in enumerate(mock.get('questions', [])[:8], 1):
                    preview.append(f"{i}. {q.get('question','')}")
                    for j, option in enumerate(q.get('options', [])):
                        label = 'أبجدوهـ'[j] if j < 6 else str(j + 1)
                        preview.append(f"   {label}) {option}")
                    if q.get('type') == 'true_false':
                        preview.append('   (اكتب صح أو خطأ)')
                result = (f"## امتحان تجريبي مؤقت: {mock.get('subject','')}\n"
                          f"معرّف الامتحان: `{mock['id']}` — المهلة: {mock.get('time_limit_minutes', 20)} دقيقة\n"
                          f"الأسئلة من اختباراتك السابقة ({len(mock.get('questions', []))} سؤال).\n\n" + '\n'.join(preview) +
                          '\n\n⏱ لبدء التوقيت اكتب: ابدأ التوقيت ' + mock['id'] +
                          f"\nثم جاوب خلال {mock.get('time_limit_minutes', 20)} دقيقة والصحح بـ: صحح الاختبار {mock['id']}: 1=ب; 2=صح; ...\n"
                          'التوقيت موثق بصدق: التصحيح يسجل إن كانت الإجابة في الميعاد أم بعده.')
            elif self.mode == 'start_mock_exam':
                mock = study_suite.start_mock_exam(str(self.payload.get('quiz_id', '')).strip())
                result = (f"## بدأ التوقيت ⏱\nالامتحان: {mock.get('source_name','')}\n"
                          f"المهلة: {mock.get('time_limit_minutes', 20)} دقيقة — سلّم قبل: {mock.get('deadline', '')[:16]}\n"
                          f"اكتب إجاباتك ثم صحح بـ: صحح الاختبار {mock['id']}: 1=ب; 2=صح; ...")
            elif self.mode == 'question_variants':
                data = study_suite.make_question_variants(str(self.payload.get('quiz_id', '')).strip(),
                                                          per_question=int(self.payload.get('per_question', 1)))
                lines = []
                for i, v in enumerate(data['variants'], 1):
                    lines.append(f"{i}. {v.get('question','')}")
                    for j, option in enumerate(v.get('options', [])):
                        label = 'أبجدوهـ'[j] if j < 6 else str(j + 1)
                        lines.append(f"   {label}) {option}")
                result = ('## بدائل أسئلة (نفس المفهوم بصياغة مختلفة)\n' + '\n'.join(lines) +
                          '\n\nالبديل يختبر فهمك لا حفظك للسؤال الأصلي — جرّب تجاوب عليها بنفسك.')
            elif self.mode == 'search_notes':
                hits = study_suite.search_notes(self.payload.get('question', ''))
                if not hits:
                    result = 'لم أجد شيئًا في ملاحظاتك عن ده. اعمل ملاحظات كورنيل من ملفك الأول.'
                else:
                    result = ('## نتائج من ملاحظاتك\n' + '\n\n'.join(
                        f"**{h['name']}**\n{h['excerpt']}" for h in hits))
            elif self.mode == 'search_tutor':
                hits = study_suite.search_tutor_history(self.payload.get('question', ''))
                if not hits:
                    result = 'مفيش جلسات معلّم سابقة فيها الموضوع ده. ابدأ جلسة بـ: درّسني: نص المسألة.'
                else:
                    result = ('## نتائج من جلسات المعلّم السابقة\n' + '\n\n'.join(
                        f"**{h['name']}**\n{h['excerpt']}" for h in hits))
            elif self.mode == 'anki_export':
                path = study_suite.export_anki_tsv(media_tools.output_dir / f"anki_{datetime.now():%Y%m%d_%H%M%S}.tsv",
                                                   subject=self.payload.get('subject', ''))
                result = ('## تصدير Anki\nتم حفظ البطاقات بصيغة Anki النصية (TSV) — '
                          'استوردها من Anki: File → Import.\n\n📊 ' + self._link(path, 'فتح ملف Anki') +
                          '\n\nجدولة المراجعة في VEIO تفضل FSRS المحلي — التصدير للتوافق مش للهجرة.')
            elif self.mode == 'anki_import':
                anki_input = self.payload.get('path') or ''
                anki_text = ''
                if not anki_input and str(self.payload.get('text') or '').lstrip().startswith('#'):
                    anki_text = str(self.payload['text'])
                stats = (study_suite.import_anki_tsv(text=anki_text) if anki_text
                         else study_suite.import_anki_tsv(anki_input))
                parts = [f"## استيراد بطاقات Anki\nتم استيراد {stats['imported']} بطاقة (مادة: {stats['subject']})."]
                if stats['duplicates']:
                    parts.append(f"تم تجاهل {stats['duplicates']} بطاقة مكررة عندي بالفعل.")
                if stats['skipped']:
                    parts.append(f"تم تجاهل {stats['skipped']} سطر غير صالح.")
                parts.append('البطاقات المستوردة مستحقة للمراجعة الآن — والجدولة FSRS المحلية.')
                result = '\n'.join(parts)
            elif self.mode == 'sync_export':
                path = study_suite.export_sync_file(
                    media_tools.output_dir / f"sync_{datetime.now():%Y%m%d_%H%M%S}.json",
                    device=self.payload.get('device', ''))
                counts = path['counts']
                result = ('## ملف مزامنة\nتم تصدير: '
                          + '، '.join(f"{name} ({count})" for name, count in counts.items() if count)
                          + f"\n\n📦 " + self._link(path['path'], 'فتح ملف المزامنة')
                          + '\n\nالملف فيه بيانات دراستك الشخصية — انقله لجهازك الآخر واستورده بـ: استورد ملف مزامنة. '
                          'مفيش سحابة ولا إرسال تلقائي.')
            elif self.mode == 'sync_import':
                sync_path = self.payload.get('path') or ''
                if not sync_path:
                    raise MediaStudyError('أرفق ملف المزامنة (.json) أولًا ثم اكتب: استورد ملف مزامنة.')
                report = study_suite.import_sync_file(sync_path)
                parts = [f"## استيراد مزامنة (من: {report.get('device') or 'جهاز آخر'})"]
                labels = {'flashcards': 'البطاقات', 'plans': 'الخطط', 'notes': 'الملاحظات', 'sessions': 'الجلسات'}
                detail = {'added': 'جديد مُضاف', 'took_remote': 'أُخذ الأحدث من الجهاز الآخر',
                          'kept_local': 'بقي المحلي (أحدث أو تعارض بلا مرجع)',
                          'identical': 'متطابق', 'merged': 'اتدمج إنجازه', 'kept_local_plan': 'بقي المحلي'}
                for name, info in report['entities'].items():
                    total = sum(v for k, v in info['stats'].items() if isinstance(v, int))
                    if not total:
                        continue
                    parts.append(f"**{labels[name]}**: " + '، '.join(
                        f"{detail.get(k, k)} {v}" for k, v in info['stats'].items() if v))
                if report.get('backups'):
                    parts.append('عملت نسخة احتياطية قبل الدمج لكل ملف — الاستعادة من صفحة النسخ الاحتياطي.')
                result = '\n'.join(parts)
            elif self.mode == 'pack_export':
                subject = str(self.payload.get('subject', '')).strip()
                if subject.lower() in {'عام', 'كل المواد', 'all'}:
                    subject = ''
                path = study_suite.export_content_pack(media_tools.output_dir / f"pack_{datetime.now():%Y%m%d_%H%M%S}.json",
                                                       subject=subject)
                result = ('## حزمة محتوى\nالحزمة فيها المصادر والبطاقات فقط — **بدون** بياناتك الشخصية '
                          '(ملف المتعلم/الإجابات/الجلسات مش بتتصدّر).\n\n📦 ' + self._link(path, 'فتح ملف الحزمة') +
                          '\n\nمشاركتها آمنة: أي حد يستوردها هيحصل على المحتوى وحده.')
            elif self.mode == 'pack_import':
                pack_input = self.payload.get('path') or ''
                if not pack_input and str(self.payload.get('text') or '').strip().startswith('{'):
                    try:
                        pack_input = json.loads(str(self.payload['text']))
                    except ValueError:
                        pack_input = ''
                stats = study_suite.import_content_pack(pack_input)
                result = (f"## استيراد حزمة محتوى\nتم استيراد {stats['sources']} مصدر و{stats['flashcards']} بطاقة "
                          f"(مادة: {stats['subject']}). البطاقات المستوردة مستحقة للمراجعة الآن.")
            elif self.mode == 'semantic_status':
                status = study_suite.semantic_status()
                result = ('## البحث الدلالي\n' + ('✅ مفعّل' if status.get('enabled') else '⛔ ' + status.get('reason', '')) +
                          '\n\nالبحث النصي الهجين (BM25 + trigram + اقتباس حرفي) شغال كامل بدون أي نموذج.')
            elif self.mode == 'knowledge_map':
                km = study_suite.knowledge_map_summary()
                if not km.get('relations') and not km.get('weak_order'):
                    result = ('## خريطة المعرفة\nالخريطة فاضية لسه — اربط موضوعات بـ: اربط: الجبر قبل التفاضل، '
                              'واسأل: نقاط ضعفي لترتيب المراجعة.')
                else:
                    lines = [f"العقد: {km['node_count']} — العلاقات: {km['relation_count']}"]
                    if km.get('relations'):
                        lines.append('\n**العلاقات:**')
                        lines += [f"• {r['from']} —{r['relation']}→ {r['to']}" for r in km['relations'][:12]]
                    if km.get('weak_order'):
                        lines.append('\n**ترتيب مراجعة نقاط الضعف (المتطلب قبل التابع):**')
                        lines += [f"{i}. {w['subject']}: {w['topic']} (إتقان {w['mastery']}%)"
                                  for i, w in enumerate(km['weak_order'], 1)]
                    result = '## خريطة المعرفة\n' + '\n'.join(lines)
            elif self.mode == 'knowledge_map_html':
                path = study_suite.export_knowledge_map_html(
                    media_tools.output_dir / f"knowledge_map_{datetime.now():%Y%m%d_%H%M%S}.html")
                result = ('## خريطة المعرفة — تصدير تفاعلي\n'
                          f"العقد: {path['nodes']} — العلاقات: {path['relations']}\n\n"
                          '🎨 ' + self._link(path['path'], 'فتح خريطة المعرفة') +
                          '\n\nالألوان من إتقانك الفعلي: أخضر متقن، برتقالي متوسط، أحمر ضعيف، '
                          'رمادي بلا أدلة كفاية. الملف يعمل بلا إنترنت وبياناتك لا تخرج من جهازك. '
                          'حدّثه بإعادة التصدير بعد تسجيل إجابات جديدة.')
            elif self.mode == 'bench_mastery':
                import study_benchmarks
                out = study_benchmarks.bkt_benchmark()
                means = out['group_means']
                result = ('## قياس محرك الإتقان (BKT)\n'
                          f"متوسط التقدير — قوي: {means['قوي']} (حقيقي 0.90)، متوسط: {means['متوسط']} (حقيقي 0.60)، "
                          f"ضعيف: {means['ضعيف']} (حقيقي 0.25)\n"
                          f"- فجوة القوي/الضعيف: {out['strong_weak_gap']}\n"
                          f"- المعايرة (متوسط |التقدير − الحقيقة|): {out['calibration_mae']}\n"
                          f"- سجل أقصر من {out['min_evidence']} إجابات: يُرفض بصدق بلا تقدير ✅\n\n"
                          'القياس على محرك BKT الحقيقي بطلاب محاكاة بإتقان معروف وبذرة ثابتة '
                          f"({out['seed']}) — النتيجة قابلة للتكرار.")
            elif self.mode == 'bench_search':
                import study_benchmarks
                out = study_benchmarks.search_benchmark(
                    media_tools.output_dir / 'bench_search.db')
                result = ('## قياس جودة البحث\n'
                          f"- Recall@5: {out['recall_at_5']}\n- MRR: {out['mrr']}\n"
                          f"- زمن الاستجابة: {out['latency_ms_avg']} مللي ثانية متوسط "
                          f"(أقصى {out['latency_ms_max']})\n\n"
                          f"المدقق: {out['docs']} مستندًا بعلاقة سؤال-مستند معلومة، على الفهرس الهجين "
                          'الحقيقي (FTS5 + الضبابي + العبارة الحرفية) وبذرة ثابتة — قياس قابل للتكرار '
                          'على جهازك، والملف المؤقت يُكتب في مجد الإخراج فقط.')
            elif self.mode == 'sync_devices_list':
                link = globals().get('LINK')
                devices = list(link.devices()) if link is not None else []
                if not devices:
                    result = ('## أجهزة الرابط\nمفيش أجهزة مربوطة لسه. الاقتران بيتم بكود لمرة واحدة '
                              'من صفحة الرابط، وبعدها تمنح صلاحية المزامنة لجهازك الآخر صراحةً بـ: '
                              'اسمح لجهاز <اسمه> بالمزامنة.')
                else:
                    parts = [f'## أجهزة الرابط ({len(devices)})']
                    for device in devices:
                        sync_ok = 'study:sync' in device.get('scopes', [])
                        parts.append(f"• {device.get('name', '')} (`{device.get('id', '')}`) — "
                                     f"صلاحيات: {', '.join(device.get('scopes', [])) or 'لا شيء'}"
                                     + ('\n  └ ✅ مزامنة الدراسة مفعّلة' if sync_ok
                                        else '\n  └ ⛔ مزامنة الدراسة غير مفعّلة — اسمح لجهاز '
                                             f"{device.get('name', '')} بالمزامنة"))
                    parts.append('\nالمزامنة لا تعمل تلقائيًا أبدًا: الجهاز المصرّح له يسحب أو يدفع بنداء صريح، '
                                 'والعمل المحلي أساس على الجهازين.')
                    result = '\n'.join(parts)
            elif self.mode == 'sync_scope_grant':
                link = globals().get('LINK')
                if link is None:
                    raise MediaStudyError('مدير الرابط غير متاح في هذه البيئة.')
                granted = link.set_device_scope(str(self.payload.get('device', '')), 'study:sync', True)
                result = (f"## صلاحية مزامنة الدراسة\n✅ تم منح `{granted['name']}` صلاحية `study:sync`.\n\n"
                          'الجهاز ده دلوقتي يقدر يسحب أو يدفع مزامنة الدراسة بنداء صريح منه فقط — '
                          'ومفيش أي مزامنة تلقائية. لعرض الأجهزة: أجهزة الرابط، ولكي تسحب الصلاحية: '
                          f"أوقف مزامنة جهاز {granted['name']}.")
            elif self.mode == 'sync_scope_revoke':
                link = globals().get('LINK')
                if link is None:
                    raise MediaStudyError('مدير الرابط غير متاح في هذه البيئة.')
                revoked = link.set_device_scope(str(self.payload.get('device', '')), 'study:sync', False)
                result = (f"## صلاحية مزامنة الدراسة\n⛔ تم سحب الصلاحية من `{revoked['name']}` — "
                          'مش هيقدر يسحب أو يدفع مزامنة تاني.\n\nباقي صلاحياته (شات/ذاكرة) زي ما هي — '
                          'لكي إلغاء الاقتران كله استخدم صفحة الرابط.')
            elif self.mode == 'presentation_start':
                item = study_suite.start_interactive_presentation(
                    str(self.payload.get('source_id', '')),
                    slide_count=int(self.payload.get('slides') or 6))
                view = study_suite.presentation_slide_view(item)
                result = (f"## عرض تفاعلي — {item['source_name']}\n"
                          f"الشريحة {view['position']} من {view['total']}\n\n"
                          f"**{view['title']}**\n{view['text'][:600]}\n\n"
                          'أجب على أسئلة العرض بـ: جاوب على العرض: <الحرف> — إجاباتك تتسجل في ملف تعلمك وتغذي مراجعاتك.')
            elif self.mode == 'presentation_answer':
                choice = str(self.payload.get('choice', ''))
                out = study_suite.answer_presentation_slide(choice)
                if not out.get('graded'):
                    view = out.get('view', {})
                    result = (f"الشريحة {view.get('position')} من {view.get('total')}:\n\n"
                              f"**{view.get('title', '')}**\n{view.get('text', '')[:600]}")
                else:
                    view = out.get('view', {})
                    parts = ['✅ إجابة صحيحة!' if out.get('correct') else '❌ إجابة غير صحيحة.']
                    if not out.get('correct') and out.get('correct_letter'):
                        parts.append(f"الإجابة الصحيحة: ({out['correct_letter']})")
                    if out.get('explanation'):
                        parts.append(f"الشرح: {out['explanation']}")
                    parts.append(f"النتيجة حتى الآن: {out.get('score', '')}")
                    if out.get('completed'):
                        presentation = study_suite.active_presentation()
                        if presentation is None:
                            parts.append('انتهى العرض — أعد تصدير التقرير من تقدمك الدراسي.')
                    else:
                        parts.append(f"\nالشريحة {view.get('position')} من {view.get('total')}:\n"
                                     f"**{view.get('title', '')}**\n{view.get('text', '')[:500]}")
                        if view.get('kind') == 'question':
                            option_lines = '\n'.join(f"({o['letter']}) {o['text']}" for o in view.get('options', []))
                            parts.append(f"{view.get('prompt', '')}\n{option_lines}\n\nجاوب بـ: جاوب على العرض: <الحرف>")
                    result = '\n'.join(parts)
            elif self.mode == 'presentation_state':
                presentation = study_suite.active_presentation()
                if presentation is None:
                    result = ('## العرض التفاعلي\nمفيش عرض جاري — ابدأ واحدًا بـ: ابدأ عرض تفاعلي\n'
                              '(يستخدم آخر ملف استوردته، أو أرفق ملفًا ثم ابدأ).')
                else:
                    view = study_suite.presentation_slide_view(presentation)
                    answered = presentation.get('answers', [])
                    result = (f"## العرض التفاعلي — {presentation.get('source_name', '')}\n"
                              f"الشريحة {view.get('position')} من {view.get('total')} — "
                              f"إجابات صحيحة: {sum(1 for a in answered if a.get('correct'))}/{len(answered)}")
                    if view.get('kind') == 'question':
                        option_lines = '\n'.join(f"({o['letter']}) {o['text']}" for o in view.get('options', []))
                        result += f"\n\n{view.get('prompt', '')}\n{option_lines}\n\nجاوب بـ: جاوب على العرض: <الحرف>"
            elif self.mode == 'handwriting_save':
                page = study_suite.save_handwriting_page(
                    str(self.payload.get('image_path', '')),
                    title=str(self.payload.get('title', '')),
                    text=str(self.payload.get('text', '')),
                    ocr_enabled=bool(self.payload.get('ocr_enabled', True)))
                if page.get('status') == 'indexed':
                    result = (f"## الكتابة اليدوية — ✅ قابلة للبحث\n"
                              f"**{page.get('title', '')}** ({page.get('image_name', '')})\n\n"
                              f"{str(page.get('text', ''))[:800]}\n\n"
                              'النص بقى جزءًا من بحث دراستك — جرّب: ابحث في الكتابة اليدوية: <كلمة>')
                else:
                    result = (f"## الكتابة اليدوية — ⏳ بانتظار OCR\n"
                              f"**{page.get('title', '')}** ({page.get('image_name', '')}) محفوظة بلا نص. "
                              'الصفحة مش هتظهر في البحث حتى يُستخرج نصها — ثبّت Tesseract OCR أو '
                              'أعد الإرسال مع النص يدويًا.')
            elif self.mode == 'handwriting_list':
                result = study_suite.handwriting_pages_overview()
            elif self.mode == 'handwriting_search':
                query = str(self.payload.get('query', ''))
                hits = study_suite.search_handwriting(query, limit=6)
                if not hits:
                    result = (f"## بحث الكتابة اليدوية\nمفيش نتيجة لـ «{query}» — "
                              'الصفحات بلا نص (بانتظار OCR) مش بتظهر في البحث.')
                else:
                    parts = [f"## بحث الكتابة اليدوية — {len(hits)} نتيجة"]
                    for hit in hits:
                        parts.append(f"• **{hit.get('name', '')}**\n  └ {str(hit.get('excerpt', ''))[:300]}")
                    result = '\n'.join(parts)
            elif self.mode == 'verbal_start':
                session = study_suite.start_verbal_review(int(self.payload.get('limit') or 8))
                view = study_suite.verbal_review_view(session)
                result = (f"## مراجعة شفوية — {view['total']} بطاقة مستحقة\n\n{view['script']}")
            elif self.mode == 'verbal_state':
                result = study_suite.verbal_review_overview()
            elif self.mode in ('verbal_known', 'verbal_unknown'):
                out = study_suite.answer_verbal_review(self.mode == 'verbal_known')
                parts = ['✅ اتسجلت: أعرف.' if self.mode == 'verbal_known' else '📝 اتسجلت: مش أعرف.']
                parts.append(f"المراجعة القادمة للبطاقة: بعد {out.get('interval_days', 0)} يوم")
                if out.get('completed'):
                    parts.append(f"\nخلصت المراجعة: {out['known']} أعرف / {out['unknown']} مش أعرف "
                                 f"من {out['total']} بطاقة — البطاقات المتأخرة هترجع قريب بدل ما تتراكم.")
                else:
                    view = out.get('view', {})
                    parts.append(f"\n{view.get('script', '')}")
                result = '\n'.join(parts)
            elif self.mode == 'teacher_overview':
                result = study_suite.teacher_mode_overview()
            elif self.mode == 'teacher_pack':
                pack = study_suite.create_teacher_lesson_pack(
                    str(self.payload.get('source_id', '')))
                result = (f"## حزمة درس — {pack['source_name']}\n\n"
                          f"{str(pack.get('summary', ''))[:1200]}\n\n"
                          f"📝 اختبار الدرس: {pack.get('quiz_questions', 0)} سؤال (معرف {pack.get('quiz_id', '')})\n"
                          f"🃏 بطاقات المراجعة: {pack.get('card_count', 0)}\n"
                          f"📄 ورقة امتحان جاهزة للطباعة: `{pack.get('exam_sheet', '')}`\n\n"
                          'طبّق ورقة الامتحان أو ابدأ عرضًا تفاعليًا: ابدأ عرض تفاعلي')
            elif self.mode == 'teacher_packs_list':
                result = study_suite.teacher_packs_overview()
            elif self.mode == 'snapshot_create':
                summary = study_suite.create_unified_snapshot()
                result = (f"## اللقطة الموحدة — ✅\n"
                          f"{summary['files']} ملف دراسة و{summary['rows']} صف في قاعدة واحدة:\n"
                          f"`{summary['path']}` ({round(summary['size_bytes'] / 1024, 1)} كيلوبايت، "
                          f"{summary['elapsed_ms']} ملي ثانية)\n\n"
                          'كل ملف داخلها محمي ببصمة — والاستعادة ترفض أي ملف تالف قبل الكتابة. '
                          'البيانات الحية زي ما هي (JSON) — القاعدة نسخة موحدة قابلة للاستعادة.')
            elif self.mode == 'snapshot_verify':
                state = study_suite.verify_unified_snapshot(str(self.payload.get('path', '')))
                result = ('✅ اللقطة سليمة — كل البصمات مطابقة: '
                          f"{state['files']} ملف و{state['rows']} صف."
                          if state.get('ok')
                          else f"⛔ اللقطة تالفة في: {state.get('bad_file')} — لا تستعدها.")
            elif self.mode == 'snapshot_restore':
                out = study_suite.restore_unified_snapshot(str(self.payload.get('path', '')))
                result = (f"## الاستعادة الموحدة — ✅\n{out['restored_files']} ملف و{out['rows']} صف "
                          f"رجعوا متطابقين ({out['elapsed_ms']} ملي ثانية).\n\n"
                          'أعد فتح التطبيق لتشغيل بياناتك المستعادة.')
            elif self.mode == 'proactive_recommendations':
                data = study_suite.proactive_recommendations()
                if not data.get('enabled'):
                    result = '## التوصيات الاستباقية\n' + data.get('summary', 'التوصيات متوقفة.')
                elif not data.get('recommendations'):
                    result = ('## التوصيات الاستباقية\n' + data.get('summary', '') +
                              '\n\nالتوصيات تيجي من بياناتك بس — راجع بطاقات أو سجّل إجابات وهتلاقي اقتراحات هنا.')
                else:
                    lines = []
                    for rec in data['recommendations']:
                        lines.append(f"• [{rec['id']}] {rec['message']}")
                    result = ('## التوصيات الاستباقية\n' + '\n'.join(lines) +
                              '\n\nلتجاهل توصية اكتب: تجاهل التوصية <المعرف> — '
                              'وترجع تظهر لو الدليل زاد. للإيقاف الكامل: أوقف توصيات الدراسة.')
            elif self.mode == 'proactive_dismiss':
                dismissed = study_suite.dismiss_recommendation(str(self.payload.get('rec_id', '')))
                if not dismissed:
                    result = ('## تجاهل توصية\nمفيش توصية بالمعرف ده في قائمتك الحالية — '
                              'اعرض التوصيات الأول بـ: توصيات دراستي.')
                else:
                    result = (f"## تجاهل توصية\nتم إخفاء التوصية `{dismissed['dismissed']}`.\n"
                              + dismissed['returns_when'])
            elif self.mode == 'proactive_off':
                study_suite.set_proactive_enabled(False)
                result = ('## التوصيات الاستباقية\nتم الإيقاف — لن تظهر اقتراحات استباقية تاني. '
                          'للتشغيل: شغّل توصيات الدراسة.')
            elif self.mode == 'proactive_on':
                study_suite.set_proactive_enabled(True)
                result = ('## التوصيات الاستباقية\nتم التشغيل — اعرضها بـ: توصيات دراستي. '
                          'التوصيات من بياناتك المحلية فقط وقابلة للتجاهل.')
            elif self.mode == 'ai_actions_review':
                pending = study_suite.pending_actions()
                if not pending:
                    result = ('## مراجعة اقتراحات الذكاء الاصطناعي\nمفيش اقتراحات معلقة — '
                              'محتواك زي ما هو. اقتراح جديد يظهر هنا قبل ما يتطبق.')
                else:
                    blocks = [f"## مراجعة اقتراحات الذكاء الاصطناعي ({len(pending)} معلق)"]
                    for action in pending:
                        blocks.append(
                            f"\n### اقتراح `{action['id']}` — {action['kind']} / {action['field']}"
                            f"\n**قبل:** {str(action.get('before', ''))[:400] or '(فارغ)'}"
                            f"\n**بعد:** {str(action.get('after', ''))[:400]}"
                            f"\nالسبب: {str(action.get('rationale', ''))[:200] or 'غير مذكور'}"
                            f"\nاقبل بـ: اقبل التغيير {action['id']} — ارفض بـ: ارفض التغيير {action['id']}")
                    result = '\n'.join(blocks) + ('\n\n**ولا اقتراح اتطبق من غير موافقتك** — '
                                                  'المحتوى بيفضل زي ما هو لحد ما تقبل.')
            elif self.mode == 'ai_action_accept':
                action = study_suite.accept_action(str(self.payload.get('action_id', '')))
                result = (f"## قبول التغيير ✅\nتم تطبيق الاقتراح `{action['id']}` على "
                          f"{action['kind']} / {action['field']}.\n"
                          f"للتراجع: تراجع عن التغيير {action['id']}")
            elif self.mode == 'ai_action_reject':
                action = study_suite.reject_action(str(self.payload.get('action_id', '')))
                result = (f"## رفض التغيير ⛔\nتم رفض الاقتراح `{action['id']}` — "
                          "محتواك لم يتغير إطلاقًا.")
            elif self.mode == 'ai_action_undo':
                action = study_suite.undo_action(str(self.payload.get('action_id', '')))
                result = (f"## تراجع عن التغيير ↩️\nتمت استعادة المحتوى السابق للاقتراح "
                          f"`{action['id']}` — المحتوى رجع زي ما كان قبل القبول.")
            elif self.mode == 'ai_propose_note':
                action = study_suite.propose_note_improvement(str(self.payload.get('note_id', '')))
                result = (f"## اقتراح تحسين ملاحظة 📝\nالنموذج اقترح تحسينًا للملخص — "
                          f"معرّف الاقتراح: `{action['id']}`.\n"
                          f"**قبل:** {str(action.get('before', ''))[:300] or '(فارغ)'}\n"
                          f"**بعد:** {str(action.get('after', ''))[:300]}\n\n"
                          f"راجعه بـ: مراجعة اقتراحات الذكاء الاصطناعي — ولن يتطبق إلا بـ: "
                          f"اقبل التغيير {action['id']}")
            elif self.mode == 'exam_sheet':
                path = study_suite.export_exam_sheet(
                    media_tools.output_dir / f"exam_{datetime.now():%Y%m%d_%H%M%S}.txt",
                    quiz_id=str(self.payload.get('quiz_id', '')).strip())
                result = ('## ورقة امتحان (وضع المعلم)\nتم تجهيز ورقة امتحان قابلة للطباعة '
                          'مع نموذج إجابة منفصل بعد فاصل صفحة — اطبع الصفحات قبل الفاصل '
                          'للطلاب، وبعده لنموذج التصحيح.\n\n📄 ' + self._link(path, 'فتح ورقة الامتحان'))
            elif self.mode == 'code_lab_status':
                status = study_suite.code_lab_status()
                if not status['enabled']:
                    result = ('## مختبر البرمجة 💻\nالحالة: **معطل** — كود الطالب لا يُنفَّذ '
                              'إطلاقًا وهو معطل.\nللتفعيل: تفعيل مختبر البرمجة '
                              '(هتلاقي حدود الأمان الحقيقية معلنة قبل التشغيل).')
                else:
                    lines = [f"## مختبر البرمجة 💻 — مفعّل ({status['submissions']} محاولة مسجلة)"]
                    for i, exercise in enumerate(status['exercises'], 1):
                        lines.append(f"{i}. **{exercise['title']}** — {exercise['prompt']}")
                    lines.append('\nاعرض تمرينًا بـ: تمرين 1 — وسلّم حلًك بـ: حل التمرين 1: <الكود>')
                    lines.append('\n**حدود الأمان:** ' + status['limits'])
                    result = '\n'.join(lines)
            elif self.mode == 'code_lab_enable':
                status = study_suite.code_lab_status()
                study_suite.code_lab_set_enabled(True)
                result = ('## تفعيل مختبر البرمجة ✅\nتم التفعيل — **حدود الأمان الحقيقية:**\n- '
                          + status['limits'] +
                          '\n\n- التصحيح ميكانيكي بمطابقة المخرجات المطلوبة، ومحاولاتك تُسجل '
                          'محليًا في جهازك فقط.\nاعرض التمارين بـ: مختبر البرمجة')
            elif self.mode == 'code_lab_disable':
                study_suite.code_lab_set_enabled(False)
                result = ('## مختبر البرمجة\nتم الإيقاف — لن يُنفَّذ أي كود طالب من الآن. '
                          'للتفعيل مجددًا: تفعيل مختبر البرمجة.')
            elif self.mode == 'code_lab_exercise':
                exercise = study_suite.code_lab_exercise(str(self.payload.get('exercise_id', '')))
                result = (f"## تمرين: {exercise['title']} ({exercise['topic']})\n"
                          f"{exercise['prompt']}\n\n**كود البداية:**\n```\n{exercise['starter']}```\n"
                          + (f"\nتلميح: {exercise['hints'][0]}\n" if exercise.get('hints') else '')
                          + f"\nسلّم حلًك بـ: حل التمرين {exercise['id'][2:]}: <الكود كاملًا في الرسالة>")
            elif self.mode == 'code_lab_submit':
                outcome = study_suite.code_lab_submit(
                    str(self.payload.get('exercise_id', '')),
                    str(self.payload.get('text') or self.payload.get('path') or ''))
                exercise = outcome['exercise']
                if outcome['timed_out']:
                    result = (f"## نتيجة التمرين ⏱\nالكود تجاوز المهلة وتم قتله — راجع الحلقات "
                              f"المفتوحة.\nالتمرين: {exercise['title']} — المدة: {outcome['duration_ms']} مللي ثانية")
                elif outcome['passed']:
                    result = (f"## نتيجة التمرين ✅\nإجابة صحيحة للتمرين: {exercise['title']} "
                              f"({outcome['duration_ms']} مللي ثانية).\nالتصحيح: {outcome['grading']}")
                else:
                    detail = f"\n**مخرجات كودك:**\n```\n{outcome['stdout'][:600] or '(فارغة)'}\n```"
                    if outcome['stderr']:
                        detail += f"\n**خطأ التنفيذ:**\n```\n{outcome['stderr'][:600]}\n```"
                    result = (f"## نتيجة التمرين ❌\nالمخرجات المطلوبة بالضبط: "
                              f"```\n{outcome['expected_output']}\n```" + detail +
                              f"\n\nالتصحيح ميكانيكي بمطابقة المخرجات — جرّب تاني، "
                              f"وممكن تلميح بـ: تمرين {exercise['id'][2:]}")
            elif self.mode == 'review_due':
                cards = study_suite.list_flashcards(due_only=True)
                _total_due = len(cards)
                try:
                    cards = cards[:max(5, int(os.getenv('LOKY_REVIEW_LIMIT', '25')))]  # جلسة مراجعة معقولة
                except ValueError:
                    cards = cards[:25]
                if not cards:
                    result = 'لا توجد بطاقات مستحقة للمراجعة الآن. أنشئ بطاقات من ملف أو راجع البطاقات القادمة لاحقًا.'
                else:
                    sections = []
                    for i, card in enumerate(cards, 1):
                        sections.append((f"{i}. {card.get('source_name','المادة')} — {card.get('id','')}",
                                         f"السؤال: {card.get('question','')}\n\nالإجابة: {card.get('answer','')}"))
                    pdf = media_tools.create_pdf(BASE_DIR, 'مراجعة_البطاقات_المستحقة', sections)
                    preview = '\n\n'.join(f"{i}. {c.get('question','')}\nID: `{c.get('id','')}`" for i, c in enumerate(cards[:12], 1))
                    result = (f"## البطاقات المستحقة ({len(cards)}" + (f" من أصل {_total_due}" if _total_due > len(cards) else "") + ")\n") + preview + '\n\n📄 ' + self._link(pdf, 'فتح ورقة المراجعة PDF') + '\nقيّم كل بطاقة بعد مراجعتها: قيّم البطاقة <ID> <0-5>.'
            elif self.mode == 'review_card':
                card = study_suite.review_flashcard(self.payload.get('card_id', ''), int(self.payload.get('quality', 3)))
                result = (f"تم تسجيل مراجعة البطاقة `{card['id']}`.\n"
                          f"موعد المراجعة القادمة: {card.get('due_at','غير متاح')}\n"
                          f"عدد مرات المراجعة: {card.get('reviews', 0)}\n"
                          'التقييم من 0 إلى 5: 0 يعني لم أتذكر، و5 يعني تذكرت بسهولة.')
            elif self.mode == 'plan':
                # المسار الافتراضي لإنشاء خطة جديدة هو المخطط التكيفي: يرتب الموضوعات
                # بإتقان الطالب وأخطائه وأوزانها وتبعياتها، ويحجز وقتًا للبطاقات المستحقة.
                plan = study_suite.create_adaptive_plan(self.payload.get('subject', 'عام'),
                                                        self.payload.get('topics', []),
                                                        self.payload.get('exam_date', ''),
                                                        int(self.payload.get('minutes', 60)),
                                                        weights=self.payload.get('weights'),
                                                        dependencies=self.payload.get('dependencies'))
                sections = [(f"{item['date']} — {item.get('kind', '')}" + (f" (أولوية {item['priority']})" if item.get('priority') else ''),
                             f"{item['topic']}\nالمدة: {item['duration_minutes']} دقيقة" + (f"\nالسبب: {item['reason']}" if item.get('reason') else ''))
                            for item in plan.get('schedule', [])]
                pdf = media_tools.create_pdf(BASE_DIR, 'خطة_مذاكرة_' + plan.get('subject', 'المادة'), sections)
                result = (f"## خطة مذاكرة تكيفية: {plan.get('subject')}\nمعرّف الخطة: `{plan['id']}`\nموعد الامتحان: {plan['exam_date']}\n"
                          f"عدد بنود الخطة: {len(plan.get('schedule', []))}\n"
                          + (f"بطاقات مستحقة أُدرجت للمراجعة: {plan.get('due_cards', 0)}\n" if plan.get('due_cards') else '') +
                          '\n'.join(f"{x['date']}: {x['topic']} ({x['duration_minutes']} دقيقة)"
                                    + (f" — {x['reason']}" if x.get('reason') else '')
                                    for x in plan.get('schedule', [])[:12]) +
                          '\n\n📄 ' + self._link(pdf, 'فتح خطة المذاكرة PDF'))
            elif self.mode == 'plan_refresh':
                plan_id = str(self.payload.get('plan_id', '')).strip()
                if not plan_id:
                    adaptive_plans = [p for p in study_suite.list_plans() if p.get('kind') == 'adaptive']
                    if not adaptive_plans:
                        raise MediaStudyError('لا توجد خطة تكيفية لتحديثها. اكتب: خطة مذاكرة: المادة | المواضيع | التاريخ.')
                    plan_id = adaptive_plans[-1]['id']
                plan = study_suite.refresh_plan(plan_id)
                pending = [i for i in plan.get('schedule', []) if not i.get('done')]
                result = (f"## تحديث خطة تكيفية: {plan.get('subject')}\n"
                          f"أُعيد ترتيب الموضوعات المتبقية على ضوء أحدث إتقان وأخطاء وبطاقات مستحقة.\n"
                          f"البنود المنجزة بقيت محفوظة ({sum(1 for i in plan.get('schedule', []) if i.get('done'))} بند).\n\n" +
                          '\n'.join(f"{x['date']}: {x['topic']} ({x['duration_minutes']} دقيقة)"
                                    + (f" — {x['reason']}" if x.get('reason') else '')
                                    for x in pending[:12]))
            elif self.mode == 'plan_today':
                rows = study_suite.plan_agenda()
                if not study_suite.list_plans():
                    result = 'ما عندكش خطط مذاكرة لسه. اكتب: خطة مذاكرة: المادة | موضوع 1، موضوع 2 | YYYY-MM-DD | 60'
                elif not rows:
                    result = '🎉 مفيش مهام مستحقة النهاردة أو متأخرة في خططك.'
                else:
                    result = '## مهام المذاكرة المستحقة\n' + '\n'.join(
                        f"{'⚠️ متأخر' if r['overdue'] else '📌 النهاردة'} — {r['subject']} — بند {r['number']}: {r['topic']} ({r['minutes']} دقيقة) — الخطة `{r['plan_id']}`"
                        for r in rows[:25]) + '\n\nلما تخلّص بند اكتب: أنجزت <معرّف الخطة> <رقم البند>'
            elif self.mode == 'plan_week':
                if not study_suite.list_plans():
                    result = 'ما عندكش خطط مذاكرة لسه. اكتب: خطة مذاكرة: المادة | موضوع 1، موضوع 2 | YYYY-MM-DD | 60'
                else:
                    week = study_suite.weekly_plan()
                    parts = ['## خطة الأسبوع']
                    for day in week['days']:
                        label = ('اليوم' if day['today'] else '') + day['weekday'] + ' ' + day['date']
                        if not day['items']:
                            parts.append(f"\n**{label}** — يوم فاضي، استغله للمراجعة أو الراحة.")
                            continue
                        parts.append(f"\n**{label}** — {len(day['items'])} مهمة — {day['minutes']} دقيقة")
                        parts += [f"• {'↪️ متأخرة معاد توزيعها' if x.get('redistributed') else '📌 مجدولة'} — "
                                  f"{x['subject']} — بند {x['number']}: {x['topic']} ({x['minutes']} دقيقة) — الخطة `{x['plan_id']}`"
                                  for x in day['items'][:8]]
                    if week['overdue_redistributed']:
                        parts.append(f"\n↪️ أعدت توزيع {week['overdue_redistributed']} مهمة متأخرة على الأسبوع — "
                                     "بدون تراكم مستحيل في يوم واحد.")
                    for exam in week['exams'][:5]:
                        score = f" — جاهزية {exam['readiness']}%" if exam.get('readiness') is not None else ""
                        parts.append(f"⏳ امتحان {exam['subject']} بعد {exam['days_left']} يوم{score}")
                    if week['due_cards']:
                        parts.append(f"🃏 عندك {week['due_cards']} بطاقة FSRS مستحقة — راجع بطاقاتي")
                    parts.append(f"\nإجمالي الأسبوع: {week['total_minutes']} دقيقة مذاكرة مخططة.")
                    result = '\n'.join(parts)
            elif self.mode == 'routine_add':
                days = [int(d) for d in (self.payload.get('days') or []) if str(d).lstrip('-').isdigit()]
                item = study_suite.add_routine(str(self.payload.get('title', '')), days,
                                               minutes=int(self.payload.get('minutes') or 30),
                                               subject=str(self.payload.get('subject', '')),
                                               time_hint=str(self.payload.get('time_hint', '')))
                day_names = '، '.join(study_suite.WEEKDAY_NAMES_AR[d] for d in item['days'])
                result = (f"## روتين دراسة جديد\n📌 {item['title']} — {day_names} — {item['minutes']} دقيقة"
                          + (f" — المادة: {item['subject']}" if item['subject'] else '')
                          + (f" — الساعة {item['time_hint']}" if item['time_hint'] else '')
                          + f"\n\nهيظهر تلقائيًا في حصاد اليوم (`حصاد اليوم`) في أيامه، "
                          f"ولإلغائه: احذف روتين {item['id']} أو بعنوانه.")
            elif self.mode == 'routine_list':
                routines = study_suite.list_routines()
                today_lines = study_suite.routine_lines()
                if not routines:
                    result = ('## روتين الدراسة\nمفيش روتين مسجّل لسه. أضف واحد بـ: '
                              'أضف روتين مراجعة رياضيات كل سبت وأحد 45 دقيقة\n\n'
                              'الروتين بيظهر تلقائيًا في حصاد اليوم في أيامه — مش مهام متراكمة، '
                              'وإلغاؤه بـ: احذف روتين <العنوان أو المعرف>.')
                else:
                    parts = [f"## روتين الدراسة ({len(routines)} روتين)"]
                    if today_lines:
                        parts.append('\n**النهاردة:**')
                        parts += today_lines
                    else:
                        parts.append('\nالنهاردة مش من أيام روتينك.')
                    parts.append('\n**كل الروتين:**')
                    parts += [f"• {r['title']} — {'، '.join(study_suite.WEEKDAY_NAMES_AR[d] for d in r['days'])}"
                              f" — {r['minutes']} دقيقة — `{r['id']}`" for r in routines]
                    result = '\n'.join(parts)
            elif self.mode == 'routine_remove':
                removed = study_suite.remove_routine(str(self.payload.get('routine_id', '')))
                if not removed:
                    result = ('## حذف روتين\nمفيش روتين نشط بالعنوان أو المعرف ده — '
                              'اعرض روتينك الأول بـ: روتين دراستي.')
                else:
                    result = ('## حذف روتين\nتم إيقاف الروتين — مش هيظهر في حصاد اليوم تاني. '
                              'روتيناتك الحالية: روتين دراستي.')
            elif self.mode == 'plan_done':
                plan_id, number = str(self.payload.get('plan_id', '')), int(self.payload.get('number', 0))
                if not study_suite.mark_plan_item(plan_id, number - 1, True):
                    raise MediaStudyError('لم أجد هذا البند؛ تحقق من معرّف الخطة ورقم البند (اكتب: خطة اليوم).')
                data = study_suite.progress()
                result = f"✅ تم تسجيل إنجاز البند {number}. المنجز: {data['plan_items_done']} من {data['plan_items_total']} بند في كل خططك."
            elif self.mode == 'session':
                item = study_suite.record_study_session(self.payload.get('subject', 'عام'), int(self.payload.get('minutes', 25)), self.payload.get('note', ''))
                result = f"تم تسجيل جلسة مذاكرة: {item['subject']} — {item['minutes']} دقيقة.\nالتاريخ: {item['created_at']}"
            elif self.mode == 'progress':
                data = study_suite.progress()
                lines = [f"المصادر المحفوظة: {data['sources']}", f"البطاقات: {data['flashcards']} (المستحق منها: {data['cards_due']})",
                         f"الاختبارات: {data['quizzes']}، المحاولات: {data['quiz_attempts']}", f"وقت المذاكرة المسجل: {data['study_hours']} ساعة",
                         f"خطط المذاكرة: {data['plans']}، المهام المكتملة: {data['plan_items_done']} من {data['plan_items_total']}",
                         f"جلسات المذاكرة: {data['sessions']}",
                         f"دفاتر الدراسة: {data.get('notebooks', 0)}، نقاط ضعف مسجلة: {data.get('learning_gaps', 0)}، جلسات تعلم موجّه: {data.get('guided_sessions', 0)}"]
                weak = study_suite.weak_topics()
                if weak: lines.append("أكثر موضوعات تحتاج مراجعة: " + "، ".join(x['topic'] for x in weak[:5]))
                for readiness in study_suite.exam_readiness():
                    score = (f"{readiness['readiness']}%" if readiness.get('readiness') is not None
                             else 'لا تقييم بعد (اعمل امتحان تشخيصي)')
                    lines.append(f"جاهزية امتحان {readiness['subject']} (بعد {readiness['days_left']} يوم): {score} — {readiness['band']} — {readiness['advice']}")
                body = '\n'.join(lines)
                pdf = media_tools.create_content_pdf('تقرير_التقدم_الدراسي', body, auto_images=0)
                result = '## تقرير تقدمك الدراسي\n' + body + '\n\n📄 ' + self._link(pdf, 'فتح التقرير PDF')
            elif self.mode == 'study_guide':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                guide = study_suite.generate_study_guide(source['id'], level=self.payload.get('level', 'متوسط'))
                sections = [('نظرة عامة', guide.get('overview', ''))]
                sections += [(str(x.get('heading', 'شرح')), str(x.get('body', ''))) for x in guide.get('sections', []) if isinstance(x, dict)]
                if guide.get('key_terms'):
                    sections.append(('مصطلحات مهمة', '\n'.join(f"{x.get('term','')}: {x.get('definition','')}" for x in guide['key_terms'] if isinstance(x, dict))))
                if guide.get('formulas'): sections.append(('قوانين ومعادلات', '\n'.join(guide['formulas'])))
                if guide.get('exam_tips'): sections.append(('نصائح الامتحان', '\n'.join(guide['exam_tips'])))
                if guide.get('self_check'): sections.append(('اختبر فهمك', '\n'.join(guide['self_check'])))
                pdf = media_tools.create_pdf(BASE_DIR, 'دليل_مذاكرة_' + source['name'], sections)
                slides = media_tools.create_study_slides(source['name'], guide)
                body = ['## دليل مذاكرة: ' + source['name'], guide.get('overview', '')]
                body.extend('• ' + str(x.get('heading', '')) + ': ' + str(x.get('body', ''))[:300] for x in guide.get('sections', []) if isinstance(x, dict))
                result = '\n\n'.join(body) + '\n\n📄 ' + self._link(pdf, 'فتح دليل المذاكرة PDF') + '\n📊 ' + self._link(slides, 'فتح عرض الشرائح PPTX')
            elif self.mode == 'glossary':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                glossary = study_suite.generate_glossary(source['id'], limit=int(self.payload.get('limit', 30)))
                terms = glossary.get('terms', [])
                sections = [(str(x.get('term', 'مصطلح')), str(x.get('definition', ''))) for x in terms]
                pdf = media_tools.create_pdf(BASE_DIR, 'قاموس_مصطلحات_' + source['name'], sections or [('ملاحظة', 'لم يتم العثور على مصطلحات واضحة.')])
                preview = '\n'.join(f"• **{x.get('term', '')}:** {x.get('definition', '')}" for x in terms[:16])
                result = f"## قاموس مصطلحات: {source['name']}\n{preview}\n\n📄 " + self._link(pdf, 'فتح قاموس المصطلحات PDF')
            elif self.mode == 'formula_sheet':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                sheet = study_suite.generate_formula_sheet(source['id'])
                sections = [('القوانين والمعادلات', '\n'.join(sheet.get('formulas', [])) or 'لم أعثر على قوانين صريحة قابلة للاستخراج.'),
                            ('الرموز', '\n'.join(sheet.get('symbols', []))),
                            ('شروط الاستخدام', '\n'.join(sheet.get('conditions', []))),
                            ('تنبيه', sheet.get('note', ''))]
                pdf = media_tools.create_pdf(BASE_DIR, 'ورقة_قوانين_' + source['name'], sections)
                shown = ['## ورقة القوانين: ' + source['name'], sections[0][1]]
                if sheet.get('symbols'): shown.append('**الرموز:**\n' + '\n'.join('• ' + x for x in sheet['symbols']))
                if sheet.get('conditions'): shown.append('**شروط الاستخدام:**\n' + '\n'.join('• ' + x for x in sheet['conditions']))
                result = '\n\n'.join(shown) + '\n\n📄 ' + self._link(pdf, 'فتح ورقة القوانين PDF')
            elif self.mode == 'compare_concepts':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                answer = study_suite.compare_concepts(source['id'], self.payload.get('concept_a', ''), self.payload.get('concept_b', ''))
                pdf = media_tools.create_content_pdf('مقارنة_مفاهيم_' + source['name'], answer)
                result = answer + '\n\n📄 ' + self._link(pdf, 'فتح المقارنة PDF')
            elif self.mode == 'mind_map':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                mind_map = study_suite.generate_mind_map(source['id'], max_nodes=int(self.payload.get('max_nodes', 12)))
                svg = media_tools.create_mind_map_svg(source['name'], mind_map)
                pdf_sections = [('الفكرة المركزية', mind_map.get('root', source['name']))]
                pdf_sections += [(f"فرع {i+1}", str(x.get('label', ''))) for i, x in enumerate(mind_map.get('nodes', []))]
                pdf = media_tools.create_pdf(BASE_DIR, 'خريطة_ذهنية_' + source['name'], pdf_sections)
                listing = '\n'.join('• ' + str(x.get('label', '')) for x in mind_map.get('nodes', []))
                result = f"## الخريطة الذهنية: {source['name']}\nالفكرة المركزية: {mind_map.get('root', '')}\n\n{listing}\n\n🧠 " + self._link(svg, 'عرض الخريطة الذهنية SVG') + '\n📄 ' + self._link(pdf, 'نسخة PDF للطباعة')
            elif self.mode == 'slides':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                guide = study_suite.generate_study_guide(source['id'], level=self.payload.get('level', 'متوسط'))
                slides = media_tools.create_study_slides(source['name'], guide)
                result = '## تم إنشاء عرض المذاكرة\n' + self._link(slides, 'فتح عرض الشرائح القابل للتعديل PPTX')
            elif self.mode == 'audio_overview':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                summary = study_suite.summarize(source['id'], style='مراجعة صوتية سهلة قبل الامتحان')
                script = f"مرحبًا. هذه مراجعة صوتية لمادة {source['name']}.\n\n{summary}\n\nفي النهاية، حاول أن تشرح أهم فكرة من الدرس دون الرجوع إلى الملف."
                audio = media_tools.create_audio_overview(source['name'], script, voice=self.payload.get('voice', DEFAULT_VOICE))
                txt = media_tools.output_dir / f"audio_script_{datetime.now():%Y%m%d_%H%M%S}.txt"
                txt.write_text(script, encoding='utf-8')
                result = '## المراجعة الصوتية جاهزة: ' + source['name'] + '\n🔊 ' + self._link(audio, 'تشغيل الملخص الصوتي') + '\n📝 ' + self._link(txt, 'قراءة نص الملخص')
            elif self.mode == 'podcast':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                summary = study_suite.summarize(source['id'], style='استخراج النقاط الأساسية لتحويلها إلى حوار بودكاست')
                pack = build_podcast_script(source['name'], summary,
                                            llm=lambda prompt: study_suite._call_llm(
                                                PODCAST_SYSTEM_PROMPT, prompt, purpose='podcast', max_tokens=2400))
                saved_podcast_voices = PARTIAL_FEATURES.state.get('podcast_voices') or None
                audio_pack = synthesize_podcast(pack['turns'], media_tools.output_dir, title=source['name'],
                                                voices=saved_podcast_voices)
                txt = media_tools.output_dir / f"podcast_script_{datetime.now():%Y%m%d_%H%M%S}.txt"
                txt.write_text(script_text(pack), encoding='utf-8')
                if audio_pack.get('stitched'):
                    audio_links = '🔊 ' + self._link(audio_pack['audio'], 'تشغيل البودكاست الكامل')
                else:
                    audio_links = '\n'.join('🔊 ' + self._link(seg, f'تشغيل المقطع {i + 1}')
                                             for i, seg in enumerate(audio_pack.get('segments', [])[:12]))
                result = (f"## البودكاست جاهز: {source['name']}\n" + describe_podcast(pack, audio_pack)
                          + '\n' + audio_links + '\n📝 ' + self._link(txt, 'قراءة نص السكريبت'))
            elif self.mode == 'audio_trim':
                src_path = Path(str(self.payload.get('path') or ''))
                done = trim_audio(src_path, media_tools.output_dir,
                                  float(self.payload.get('start', 0)), float(self.payload.get('end', 0)))
                result = describe_audio_result('trim', done) + '\n🔊 ' + self._link(done['output'], 'تشغيل الملف الناتج')
            elif self.mode == 'audio_volume':
                src_path = Path(str(self.payload.get('path') or ''))
                done = change_volume(src_path, media_tools.output_dir, float(self.payload.get('factor', 1.5)))
                result = describe_audio_result('volume', done) + '\n🔊 ' + self._link(done['output'], 'تشغيل الملف الناتج')
            elif self.mode == 'audio_speed':
                src_path = Path(str(self.payload.get('path') or ''))
                done = change_speed(src_path, media_tools.output_dir, float(self.payload.get('factor', 1.25)))
                result = describe_audio_result('speed', done) + '\n🔊 ' + self._link(done['output'], 'تشغيل الملف الناتج')
            elif self.mode == 'audio_normalize':
                src_path = Path(str(self.payload.get('path') or ''))
                done = normalize_volume(src_path, media_tools.output_dir, float(self.payload.get('target', 0.15)))
                result = describe_audio_result('normalize', done) + '\n🔊 ' + self._link(done['output'], 'تشغيل الملف الناتج')
            elif self.mode == 'audio_merge':
                paths_list = [str(x) for x in (self.payload.get('paths') or [])]
                done = concat_wav(paths_list, media_tools.output_dir)
                result = describe_audio_result('merge', done) + '\n🔊 ' + self._link(done['output'], 'تشغيل الملف المدموج')
            elif self.mode == 'adaptive_lesson':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                lesson = study_suite.generate_adaptive_lesson(source['id'], level=self.payload.get('level', 'مبسط'))
                pdf = media_tools.create_content_pdf('درس_علاجي_' + source['name'], lesson)
                weak = study_suite.weak_topics(source['id'])
                gap_text = '\n'.join(f"• {x['topic']} ({x['misses']} أخطاء)" for x in weak) or 'لا توجد أخطاء مسجلة بعد؛ تم اختيار المفاهيم الأساسية من المصدر.'
                result = '## درس مخصص حسب مستواك\n' + lesson + '\n\n### نقاط تحتاج مراجعة\n' + gap_text + '\n\n📄 ' + self._link(pdf, 'فتح الدرس PDF')
            elif self.mode == 'guided_start':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                session = study_suite.start_guided_learning(source['id'], self.payload.get('topic', ''))
                result = f"## بدأ التعلم الموجّه\nالجلسة: `{session['id']}`\nالخطوة: {session['step']}\n\n" + session['messages'][-1]['content'] + '\n\nأجب مباشرة بكتابة: إجابة الدرس: ثم إجابتك.'
            elif self.mode == 'guided_answer':
                session = study_suite.continue_guided_learning(self.payload.get('answer', ''))
                result = f"## التعلم الموجّه — الخطوة {session['step']}\n" + session['messages'][-1]['content'] + '\n\nاكتب: إجابة الدرس: ثم إجابتك للمتابعة.'
            elif self.mode == 'tutor_start':
                pack = study_suite.start_tutor_session(self.payload.get('question', ''))
                status = pack.get('status')
                if status == 'unavailable_needs_model':
                    raise MediaStudyError('جلسة المعلّم تحتاج نموذجًا نصيًا جاهزًا. تحقق من مزود LOKY ومفتاحه وحاول تاني.')
                if status == 'unparseable_model_output':
                    raise MediaStudyError('لم أستطع فهم مخرجات النموذج لهذه المسألة. جرّب صياغتها أو إعادة المحاولة.')
                result = pack['messages'][-1]['content']
            elif self.mode == 'tutor_answer':
                session = study_suite.tutor_answer(self.payload.get('answer', ''))
                result = session['messages'][-1]['content']
            elif self.mode == 'tutor_hint':
                session = study_suite.tutor_hint()
                result = session['messages'][-1]['content']
            elif self.mode == 'tutor_reveal':
                session = study_suite.tutor_reveal()
                result = session['messages'][-1]['content']
            elif self.mode == 'tutor_solve':
                from loky_tutor_engine import TutorEngine
                engine = TutorEngine(study_suite, getattr(study_suite, 'llm', None))
                pack = engine.solve_stepwise(self.payload.get('question', ''))
                if pack.get('status') not in ('ok', 'ok_with_failed_steps'):
                    if pack.get('status') == 'unavailable_needs_model':
                        raise MediaStudyError('حل المسائل خطوة بخطوة يحتاج نموذجًا نصيًا جاهزًا. تحقق من مزود LOKY ومفتاحه وحاول تاني.')
                    raise MediaStudyError('لم أستطع فهم مخرجات النموذج لهذه المسألة. جرّب صياغتها أو إعادة المحاولة.')
                lines = ['## حل خطوة بخطوة — مع تحقق حسابي']
                if pack.get('givens'):
                    lines.append('**المعطيات:** ' + '؛ '.join(pack['givens']))
                if pack.get('required'):
                    lines.append('**المطلوب:** ' + str(pack['required']))
                for step in pack.get('steps', []):
                    mark = '✅' if step.get('verified') is True else ('⚠️' if step.get('verified') is False else '•')
                    row = f"{mark} **الخطوة {step['n']}:** {step['explanation']}"
                    if step.get('expression'):
                        row += f"\n   الحساب: `{step['expression']}` = {step.get('result')}"
                    if step.get('verified') is False:
                        row += '\n   (نتيجة هذه الخطوة لا تطابق الحساب الفعلي — راجعها)'
                    lines.append(row)
                if pack.get('failed_steps'):
                    lines.append('⚠️ **خطوات لم تُتحقق:** ' + '، '.join(str(x) for x in pack['failed_steps']) + ' — راجعها قبل الاعتماد على الحل.')
                if pack.get('hint'):
                    lines.append('💡 **تلميح لو عايز تحاول بنفسك الأول:** ' + str(pack['hint']))
                    if pack.get('hint_replaced'):
                        lines.append('*(التلميح الأصلي كان سيكشف الإجابة فاستُبدل بتلميح آمن.)*')
                lines.append('**الإجابة النهائية:** ' + str(pack.get('answer', '')))
                lines.append(f"محرك التحقق: `{pack.get('verification_engine', 'local')}` — كل خطوة رقمية اتتأكد من ناتجها.")
                result = '\n\n'.join(lines)
            elif self.mode == 'curriculum_set':
                import loky_curriculum as curriculum
                row = study_suite.set_curriculum(self.payload.get('track', ''))
                subjects = curriculum.track_subjects(row['track'])
                lines = [f"## تم تحديد شعبتك: {row['track']}",
                         "المعلم هيالتزم دلوقتي بمواد ووحدات منهج شعبتك، والخطط تتملأ تلقائيًا من وحدات المادة.",
                         ""]
                for name, topics in subjects.items():
                    lines.append(f"**{name}** ({len(topics)} وحدة): " + "، ".join(topics[:5]) + ("…" if len(topics) > 5 else ""))
                result = "\n".join(lines)
            elif self.mode == 'curriculum_show':
                current = study_suite.curriculum()
                if not current:
                    result = ("ما حددتش شعبتك لسه. اكتب: إعداد المنهج: علمي علوم — أو علمي رياضة — أو أدبي.\n"
                              "بعد تحديد الشعبة المعلم يشرح بمصطلحات منهجك والخطط تتملأ من وحدات المواد تلقائيًا.")
                else:
                    import loky_curriculum as curriculum
                    result = ("## منهجك المحفوظ\n" + curriculum.track_summary(str(current.get('track', '')))
                              + f"\nآخر تحديث: {current.get('updated_at', '')}")
            elif self.mode == 'notebook_create':
                source_ids = []
                if str(self.payload.get('text', '')).strip() or self.payload.get('path'):
                    source = self._ensure_source(study_suite, media_tools, self.payload)
                    source_ids.append(source['id'])
                notebook = study_suite.create_notebook(self.payload.get('title', 'دفتر جديد'),
                                                       self.payload.get('subject', 'عام'),
                                                       self.payload.get('description', ''), source_ids)
                result = f"## تم إنشاء دفتر الدراسة: {notebook['title']}\nالمعرّف: `{notebook['id']}`\nالمادة: {notebook['subject']}\nالمصادر المضافة: {len(source_ids)}\n\nأرفق ملفات أخرى واكتب: أضف المصدر إلى الدفتر {notebook['id']}"
            elif self.mode == 'notebook_add':
                source = self._ensure_source(study_suite, media_tools, self.payload)
                notebook_id = str(self.payload.get('notebook_id', ''))
                if not study_suite.add_source_to_notebook(notebook_id, source['id']):
                    raise MediaStudyError('لم أستطع إضافة المصدر؛ تحقق من معرّف الدفتر.')
                notebook = study_suite.get_notebook(notebook_id)
                result = f"تمت إضافة {source['name']} إلى دفتر {notebook.get('title', '')}."
            elif self.mode == 'notebook_list':
                rows = study_suite.list_notebooks()
                result = '## دفاتر الدراسة\n' + ('\n'.join(f"• {x['title']} — {x['subject']} — {x['source_count']} مصدر — ID: `{x['id']}`" for x in rows) if rows else 'لم تنشئ دفاتر بعد. اكتب: دفتر دراسة: اسم الدفتر')
            elif self.mode == 'classify_source':
                # تصحيح تصنيف مصدر قديم أو غير مصنف — المادة تُحدَّد صراحةً من المستخدم.
                updated = study_suite.update_source_subject(str(self.payload.get('source_id', '')),
                                                            str(self.payload.get('subject') or 'عام'),
                                                            str(self.payload.get('notebook_id') or ''))
                if not updated:
                    raise MediaStudyError('لم أجد هذا المصدر؛ اكتب: قائمة مصادري لعرض المعرّفات.')
                result = (f"تم تصنيف «{updated['name']}» في مادة: {updated['subject']}. "
                          f"الاختبارات والبطاقات المنشأة منه تبقى مرتبطة به عبر معرّفه.")
            elif self.mode == 'graph_link':
                source_topic = str(self.payload.get('source_topic') or '')
                target_topic = str(self.payload.get('target_topic') or '')
                outcome = study_suite.graph_link(
                    str(self.payload.get('source_subject') or '') or study_suite.resolve_topic_subject(source_topic),
                    source_topic,
                    str(self.payload.get('target_subject') or '') or study_suite.resolve_topic_subject(target_topic),
                    target_topic,
                    'prerequisite_of')
                status = outcome.get('status')
                if status == 'cycle_rejected':
                    raise MediaStudyError('الربط ده بيعمل دورة في المتطلبات السابقة (A قبل B قبل A) — مرفوض.')
                if status == 'exists':
                    result = 'الربط ده محفوظ من قبل — لا تكرار.'
                else:
                    result = (f"## خريطة المعرفة\n«{self.payload.get('source_topic')}» بقت متطلبًا سابقًا "
                              f"لـ«{self.payload.get('target_topic')}».\n"
                              "ترتيب الدراسة المقترح لنقاط ضعفك هيسأل عن المتطلب الأول.")
            elif self.mode == 'graph_order':
                ordered = study_suite.graph_weak_study_order()
                if not ordered:
                    result = '## ترتيب نقاط الضعف\nمفيش موضوعات ضعيفة مسجلة — كمّل مذاكرة عادي.'
                else:
                    lines = ['## ترتيب نقاط الضعف حسب المتطلبات السابقة']
                    for i, item in enumerate(ordered, 1):
                        prereq = '، '.join(item.get('prerequisites', [])) or 'لا متطلبات'
                        lines.append(f"{i}. {item['topic']} — إتقان {item['mastery']}% "
                                     f"(المتطلبات: {prereq})")
                    result = '\n'.join(lines)
            elif self.mode == 'adaptive_quiz':
                quiz = study_suite.create_adaptive_quiz(int(self.payload.get('count', 10) or 10))
                lines = [f"## اختبار تكيفي — {len(quiz['questions'])} سؤال",
                         quiz.get('plan_note', ''), '']
                for i, q in enumerate(quiz['questions'], 1):
                    if q.get('type') == 'mcq':
                        opts = '\n'.join(f"   {chr(1571 + j)}) {o}" for j, o in enumerate(q.get('options', [])))
                        lines.append(f"{i}. {q['question']}\n{opts}")
                    elif q.get('type') == 'true_false':
                        lines.append(f"{i}. (صح/خطأ) {q['question']}")
                    else:
                        lines.append(f"{i}. {q['question']}")
                lines.append('\nاكتب: إجابات الاختبار: أ، ب... بالترتيب.')
                result = '\n'.join(lines)
            elif self.mode == 'error_drills':
                drills = study_suite.error_drills()
                if not drills:
                    result = '## تدريب على أخطائي\nمفيش نمط خطأ متكرر مسجل (تكرارين أو أكتر) — كمّل مذاكرة عادي.'
                else:
                    lines = [f"## تدريب علاجي — {len(drills)} تمرين على أنماط أخطائك"]
                    for i, drill in enumerate(drills, 1):
                        lines.append(f"{i}. [{drill['error_type']}] {drill['question']}")
                    lines.append('\nجاوب كل تمرين، والبطاقات المرتبطة مستحقة في مراجعتك القادمة.')
                    result = '\n'.join(lines)
            elif self.mode == 'teachback':
                session = study_suite.tutor_teachback(str(self.payload.get('explanation', '')))
                result = session['messages'][-1]['content']
            elif self.mode == 'pdf':
                title = str(self.payload.get('title') or 'مستند VEIO')
                content = str(self.payload.get('content') or '')
                paths = self.payload.get('images', [])
                if self.payload.get('privacy_local_only'):
                    media_tools.auto_images_enabled = False  # لا نرسل وصفًا للصور لخدمة سحابية
                    auto_n = 0
                else:
                    auto_n = self.payload.get('auto_images')  # None = تلقائي
                path = media_tools.create_content_pdf(title, content, paths, auto_images=auto_n)
                result = '📄 تم إنشاء ملف PDF، ويمكنك فتحه من هنا:\n' + self._link(path, 'فتح ملف PDF')
                _n_img = len(getattr(media_tools, 'last_image_errors', []) or [])
                if _n_img:
                    result += f'\n⚠️ تعذر توليد {_n_img} صورة: ' + media_tools.last_image_errors[0][:300]
            else:
                raise MediaStudyError('نوع مهمة الوسائط غير معروف.')
            if not self.isInterruptionRequested():
                self.result_ready.emit(result)
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.error_ready.emit(str(exc))


whisper_model = None
class FuncWorker(QThread):
    """يشغّل دالة طويلة في الخلفية (تصدير ملفات، صور، رؤية الشاشة…) ويعيد نصًا للمحادثة."""
    result_ready = Signal(str)
    error_ready = Signal(str)
    progress_ready = Signal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            self.result_ready.emit(str(self.fn(self.progress_ready.emit)))
        except (MediaStudyError, AgentError, ValueError) as exc:
            self.error_ready.emit(str(exc))
        except Exception as exc:
            self.error_ready.emit(f'{type(exc).__name__}: {exc}')


class EvalWorker(QThread):
    """يشغّل اختبار الذكاء على النموذج الحالي ويقارن بالمرة السابقة."""
    result_ready = Signal(str)
    error_ready = Signal(str)
    progress_ready = Signal(str)

    def run(self):
        try:
            if str(os.environ.get('LOKY_EVAL_BACKEND', '')).strip().lower() == 'deepeval':
                # مسار تقييم بديل اختياري (DeepEval) — الافتراضي يفضل زي ما هو.
                from loky_eval_deepeval import run_deepeval_eval
                report = run_deepeval_eval(
                    lambda messages, **kw: _luna_model_complete(messages, **kw),
                    progress=self.progress_ready.emit)
            else:
                report = run_eval(lambda messages, **kw: _luna_model_complete(messages, **kw),
                                  progress=self.progress_ready.emit)
            history = save_eval_history(BASE_DIR / 'eval_history.json', report,
                                        model=f'{MODEL_ROUTER.provider}/{MODEL_ROUTER.model}')
            self.result_ready.emit(format_eval_report(report, history))
        except Exception as exc:
            self.error_ready.emit(f'{type(exc).__name__}: {exc}')


def _format_council_result(result: dict) -> str:
    agents_map = _agent_route.__globals__['AGENTS']
    answers = result.get('answers', {})
    out = [f"مجلس المراجعة ({len(answers)} وكلاء: {', '.join(result.get('roles', []))})"]
    for key, text in answers.items():
        label = agents_map[key].label if key in agents_map else key
        snippet = ' '.join(str(text).split())[:400]
        out.append(f"• {label}: {snippet}")
    errors = result.get('errors', {})
    if errors:
        out.append('مراحل لم تكتمل:')
        out.extend(f"- {role}: {error}" for role, error in errors.items())
    agreement = result.get('agreement')
    if agreement is None:
        out.append('تنبيه: المراجعة غير مكتملة؛ لا توجد نسبة اتفاق موثوقة.')
    else:
        out.append(f'مؤشر الاتفاق التقديري: {agreement}%')
    conflicts = result.get('conflicts', [])
    if conflicts:
        out.append('تعارضات مكتشفة:')
        out.extend(f"- {c}" for c in conflicts)
    final = str(result.get('final', '')).strip()
    if final:
        out.append(f"الإجابة الموحّدة بعد المراجعة:\n{final}")
    return '\n'.join(out).strip() or 'لم يصل رد من مجلس المراجعة.'


class CouncilWorker(QThread):
    """مجلس المراجعة متعدد الوكلاء: أكثر من وكيل متخصص يجيب، مراجع يكشف التعارض،
    ثم إجابة موحّدة. استشاري فقط: لا ينفّذ أدوات ولا يلمس الملفات."""
    result_ready = Signal(str)
    error_ready = Signal(str)
    progress_ready = Signal(str)

    def __init__(self, task: str, context: str):
        super().__init__()
        self.task, self.context = task, context
        self._cancelled = False

    def cancel(self):
        self._cancelled = True
        self.requestInterruption()

    def run(self):
        try:
            self.progress_ready.emit('شغّلت مجلس المراجعة: أكثر من وكيل متخصص بيراجعوا طلبك…')
            result = AGENT_ORCHESTRATOR.council(self.task, self.context)
            if self._cancelled:
                return
            self.result_ready.emit(_format_council_result(result))
        except Exception as exc:
            if not self._cancelled:
                self.error_ready.emit(f'{type(exc).__name__}: {str(exc)[:300]}')


class ToolAgentWorker(QThread):
    """وكيل الأدوات: يخطط، ينفذ أدوات (حساب، بحث، ملفاتك…)، يراجع نفسه، ثم يجيب."""
    result_ready = Signal(str)
    error_ready = Signal(str)
    progress_ready = Signal(str)
    confirm_requested = Signal(str)
    verification_ready = Signal(object)

    def __init__(self, task: str, context: str, level: str, tools: list, max_steps: int = 16, max_seconds: int = 210,
                 tool_event_listener=None):
        super().__init__()
        self.task, self.context, self.level, self.tools = task, context, level, tools
        self.max_steps = max(1, min(int(max_steps), 40))
        self.max_seconds = max(30, min(int(max_seconds), 600))
        self._confirm_event = threading.Event()
        self._confirm_answer = False
        self._cancelled = False
        self._tool_event_listener = tool_event_listener if callable(tool_event_listener) else None

    def answer_confirm(self, ok: bool):
        self._confirm_answer = bool(ok) and not self._cancelled
        self._confirm_event.set()

    def cancel(self):
        """Request cooperative cancellation and release any pending approval wait."""
        self._cancelled = True
        self.requestInterruption()
        self._confirm_answer = False
        self._confirm_event.set()

    def _confirm(self, text: str) -> bool:
        if self._cancelled:
            return False
        self._confirm_event.clear()
        self._confirm_answer = False
        if self._cancelled:
            return False
        self.confirm_requested.emit(text)
        self._confirm_event.wait(180)  # no response within 3 minutes = reject
        return self._confirm_answer and not self._cancelled

    def run(self):
        try:
            if self._cancelled:
                return
            agent = ToolAgent(
                llm=lambda messages, **kw: _luna_model_complete(messages, **kw),
                tools=self.tools, confirm=self._confirm, progress=self.progress_ready.emit,
                should_stop=lambda: bool(LOK.emergency_stopped or self.isInterruptionRequested()),
                level=self.level, max_steps=self.max_steps, max_seconds=self.max_seconds,
                grant_permission=_grant_agent_permission,
                tool_event_listener=self._tool_event_listener)
            res = agent.run(self.task, self.context)
            if self._cancelled or self.isInterruptionRequested():
                return
            self.verification_ready.emit(res.verified)
            notes = []
            if res.tools_used:
                notes.append('🔧 الأدوات: ' + '، '.join(res.tools_used))
            if res.verified is True:
                notes.append('✅ الإجابة اتراجعت')
            elif res.corrected:
                notes.append('✏️ الإجابة اتصحّحت بعد المراجعة')
            elif res.verified is False:
                notes.append('⚠️ المراجعة لقت ملاحظات')
            self.result_ready.emit(res.text + ('\n\n' + ' • '.join(notes) if notes else ''))
        except Exception as exc:
            if not self._cancelled and not self.isInterruptionRequested():
                self.error_ready.emit(f'{type(exc).__name__}: {exc}')


class ComputerAgentWorker(QThread):
    """وكيل التحكم بالجهاز: يرى الشاشة وينفذ خطوة خطوة، مع تأكيد فوري للخطوات الحساسة."""
    result_ready = Signal(str)
    error_ready = Signal(str)
    progress_ready = Signal(str)
    confirm_requested = Signal(str)
    outcome_ready = Signal(object)

    def __init__(self, task: str, api_key: str, monitor_index: int = 1,
                 sandbox_runner=None, control_lock=None):
        super().__init__()
        self.task = task
        self.api_key = api_key
        self.monitor_index = int(monitor_index)
        self.sandbox_runner = sandbox_runner
        self.control_lock = control_lock
        self._confirm_event = threading.Event()
        self._confirm_answer = False
        self._cancelled = False

    def answer_confirm(self, ok: bool):
        self._confirm_answer = bool(ok) and not self._cancelled
        self._confirm_event.set()

    def cancel(self):
        """Request cooperative cancellation and release any pending approval wait."""
        self._cancelled = True
        self.requestInterruption()
        self._confirm_answer = False
        self._confirm_event.set()

    def _confirm(self, text: str) -> bool:
        if self._cancelled:
            return False
        self._confirm_event.clear()
        self._confirm_answer = False
        if self._cancelled:
            return False
        self.confirm_requested.emit(text)
        self._confirm_event.wait(180)  # no response within 3 minutes = reject
        return self._confirm_answer and not self._cancelled

    def run(self):
        driver = None
        try:
            if self._cancelled:
                return
            driver = PyAutoGuiDriver(monitor_index=self.monitor_index)
            self.progress_ready.emit("الشاشة المختارة: " + driver.monitor_label)
            agent = ComputerAgent(
                driver=driver,
                vision=GeminiVision(self.api_key),
                confirm=self._confirm,
                progress=self.progress_ready.emit,
                should_stop=lambda: bool(LOK.emergency_stopped or self.isInterruptionRequested()),
                launch_app=_cc_launch_app,
                log_dir=BASE_DIR / 'agent_logs',
                sandbox_runner=self.sandbox_runner,
                control_lock=self.control_lock,
            )
            result = agent.run(self.task)
            if self._cancelled or self.isInterruptionRequested():
                return
            self.outcome_ready.emit(agent.last_outcome)
            self.result_ready.emit(result)
        except AgentError as exc:
            if not self._cancelled and not self.isInterruptionRequested():
                self.error_ready.emit(str(exc))
        except Exception as exc:
            if not self._cancelled and not self.isInterruptionRequested():
                self.error_ready.emit(f'{type(exc).__name__}: {exc}')
        finally:
            if driver is not None:
                driver.close()


class ControlReplayWorker(QThread):
    """إعادة تشغيل الخطوات الآمنة لجلسة تحكم مسجّلة — بدون رؤية ولا خطوات حساسة."""
    result_ready = Signal(str)
    error_ready = Signal(str)
    progress_ready = Signal(str)

    def __init__(self, actions: list, control_lock=None, lock_owner: str = '',
                 lock_timeout: float = 30.0):
        super().__init__()
        self.actions = actions
        # قفل الإدخال المشترك (واجهة التحكم الموحدة): None = السلوك القديم بلا قفل.
        self._control_lock = control_lock
        self._lock_owner = str(lock_owner or ('control_replay-' + str(id(self) % 100000)))
        self._lock_timeout = max(5.0, float(lock_timeout))

    def run(self):
        try:
            if self._control_lock is None:
                self._run_unlocked()
                return
            with self._control_lock.session(self._lock_owner, timeout=self._lock_timeout):
                self._run_unlocked()
        except Exception as exc:
            # ControlLockTimeout (قفل محجوز) يخرج من هنا كرسالة خطأ صادقة.
            self.error_ready.emit(f'{type(exc).__name__}: {exc}')

    def _run_unlocked(self):
        try:
            replayer = ControlSessionReplayer(
                driver=PyAutoGuiDriver(),
                plan_actions=self.actions,
                launch_app=_cc_launch_app,
                progress=self.progress_ready.emit,
                should_stop=lambda: bool(LOK.emergency_stopped or self.isInterruptionRequested()),
                log_dir=BASE_DIR / 'agent_logs',
            )
            self.result_ready.emit(replayer.run())
        except Exception as exc:
            self.error_ready.emit(f'{type(exc).__name__}: {exc}')


class ControlDiagnosisWorker(QThread):
    """تشخيص سبب فشل آخر جلسة تحكم — من السجل ولقطة الشاشة (إن سمحت الخصوصية)."""
    result_ready = Signal(str)
    error_ready = Signal(str)

    def __init__(self, session_path: str, api_key: str, include_screen: bool):
        super().__init__()
        self.session_path = session_path
        self.api_key = api_key
        self.include_screen = include_screen

    def run(self):
        try:
            vision = GeminiVision(self.api_key)
            screenshot = capture_control_screen if self.include_screen else None
            self.result_ready.emit(diagnose_control_failure(self.session_path, vision, screenshot))
        except AgentError as exc:
            self.error_ready.emit(str(exc))
        except Exception as exc:
            self.error_ready.emit(f'{type(exc).__name__}: {exc}')


class VoiceWorker(QThread):
    text_ready = Signal(str)
    error_ready = Signal(str)

    def cancel(self):
        self.requestInterruption()
        try: self._stop.set()
        except AttributeError: pass
        try: sd.stop()
        except Exception: pass
        try:
            if getattr(self, '_realtime_recorder', None) is not None:
                self._realtime_recorder.shutdown()
        except Exception:
            pass

    def run(self):
        try:
            backend = str(os.getenv('LOKY_ASR_BACKEND', 'faster-whisper')).strip().lower()
            if backend in {'realtimestt', 'realtime-stt'}:
                from loky_speech import create_realtimestt_recorder, fix_transcript
                self._realtime_recorder = create_realtimestt_recorder()
                try:
                    text = fix_transcript(self._realtime_recorder.text())
                finally:
                    self._realtime_recorder.shutdown()
                    self._realtime_recorder = None
                if text and not self.isInterruptionRequested():
                    self.text_ready.emit(text)
                elif not self.isInterruptionRequested():
                    self.error_ready.emit('RealtimeSTT لم يلتقط كلامًا واضحًا. جرّب مرة أخرى.')
                return
            self._stop = threading.Event()
            audio = record_utterance(self._stop, wait_start_s=8.0, max_s=25.0)
            if self.isInterruptionRequested() or self._stop.is_set():
                return
            if audio is None or len(audio) < 4000:
                self.error_ready.emit('مسمعتش كلام واضح. جرّب تاني وقرّب من الميكروفون شوية.')
                return
            text = whisper_transcribe(audio)
            if text:
                self.text_ready.emit(text)
            else:
                self.error_ready.emit('مفهمتش الكلام، ممكن تعيد؟')
        except Exception as e:
            self.error_ready.emit(str(e))


class ContinuousVoiceWorker(QThread):
    """Foreground continuous microphone listener; pauses while LOKY answers."""
    text_ready = Signal(str)
    error_ready = Signal(str)
    status_ready = Signal(str)

    def __init__(self):
        super().__init__()
        self._resume_event = threading.Event()
        self._resume_event.set()
        self._stop_event = threading.Event()
        self._realtime_recorder = None

    def pause(self):
        self._resume_event.clear()

    def resume(self):
        if not self._stop_event.is_set():
            self._resume_event.set()

    def cancel(self):
        self._stop_event.set()
        self._resume_event.set()
        self.requestInterruption()
        try:
            sd.stop()
        except Exception:
            pass
        try:
            if self._realtime_recorder is not None:
                self._realtime_recorder.shutdown()
        except Exception:
            pass

    def _run_realtimestt(self):
        from loky_speech import create_realtimestt_recorder, fix_transcript
        recorder = create_realtimestt_recorder()
        self._realtime_recorder = recorder
        try:
            while not self._stop_event.is_set() and not self.isInterruptionRequested():
                if not self._resume_event.wait(0.2):
                    continue
                text = fix_transcript(recorder.text())
                if text and not self._stop_event.is_set() and self._resume_event.is_set():
                    self.pause()
                    self.text_ready.emit(text)
        finally:
            self._realtime_recorder = None
            try:
                recorder.shutdown()
            except Exception:
                pass

    def run(self):
        self.status_ready.emit('CONTINUOUS LISTENING  •  MICROPHONE ACTIVE')
        try:
            backend = str(os.getenv('LOKY_ASR_BACKEND', 'faster-whisper')).strip().lower()
            if backend in {'realtimestt', 'realtime-stt'}:
                self._run_realtimestt()
                return
            warm_up_asr()
            while not self._stop_event.is_set() and not self.isInterruptionRequested():
                if not self._resume_event.wait(0.2):
                    continue
                audio = record_utterance(self._stop_event, wait_start_s=1.0, max_s=25.0)
                if self._stop_event.is_set() or self.isInterruptionRequested():
                    break
                if audio is None or len(audio) < 4000 or not self._resume_event.is_set():
                    continue
                text = whisper_transcribe(audio)
                if text and not self._stop_event.is_set():
                    self.pause()
                    self.text_ready.emit(text)
        except Exception as error:
            if not self._stop_event.is_set():
                self.error_ready.emit(str(error))


class SpeechInterruptMonitor(QThread):
    """Listen for sustained nearby speech while LOKY audio is playing.

    Uses short 20 ms microphone frames and conservative energy/peak gates.
    It never records or stores audio; it only emits a one-shot interruption event.
    Headphones reduce false triggers from LOKY speaker playback.
    """
    speech_detected = Signal()
    error_ready = Signal(str)

    def __init__(self):
        super().__init__()
        self._stop_event = threading.Event()
        self._triggered = threading.Event()
        self._speech_frames = 0

    def cancel(self):
        self._stop_event.set()
        self.requestInterruption()

    def run(self):
        try:
            def on_audio(indata, frames, timing, status):
                if self._stop_event.is_set() or self._triggered.is_set():
                    return
                samples = indata[:, 0]
                if len(samples) == 0:
                    return
                rms = float((samples * samples).mean() ** 0.5)
                peak = float(abs(samples).max())
                # Several consecutive energetic frames are required to reject clicks.
                if rms >= 0.022 and peak >= 0.045:
                    self._speech_frames += 1
                else:
                    self._speech_frames = max(0, self._speech_frames - 2)
                if self._speech_frames >= 7 and not self._triggered.is_set():
                    self._triggered.set()
                    self.speech_detected.emit()

            with sd.InputStream(samplerate=16000, channels=1, dtype='float32',
                                blocksize=320, callback=on_audio):
                while not self._stop_event.wait(0.05):
                    if self._triggered.is_set():
                        break
        except Exception as error:
            if not self._stop_event.is_set():
                self.error_ready.emit(f'{type(error).__name__}: {error}')


class TTSWorker(QThread):
    file_ready = Signal(str)
    viseme_ready = Signal(list)
    error_ready = Signal(str)

    def __init__(self, text, voice, rate='-5%'):
        super().__init__()
        self.text, self.voice, self.rate = text, voice, rate
        self._cancelled = threading.Event()
        self.output_path = None
        self.viseme_timeline = []
        self.prosody_timeline = []

    def cancel(self):
        self._cancelled.set()
        self.requestInterruption()

    def _emit_optional_arabic_alignment(self, audio_path, transcript):
        if not PARTIAL_FEATURES.state.get('arabic_tts_alignment_enabled', False):
            return
        if not re.search(r'[\\u0600-\\u06ff]', str(transcript or '')):
            return
        if self._cancelled.is_set() or self.isInterruptionRequested():
            return
        try:
            from loky_speech import align_arabic_tts_file
            timeline = align_arabic_tts_file(audio_path, transcript)
            if timeline and not self._cancelled.is_set() and not self.isInterruptionRequested():
                self.viseme_ready.emit(timeline)
        except Exception as error:
            LOK.audit('arabic_tts_alignment_fallback', {
                'error': type(error).__name__,
                'message': str(error)[:180],
            })

    def run(self):
        path = None
        try:
            clean_text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', ' ', str(self.text or '')).strip()
            clean_text = re.sub(r'\s+', ' ', clean_text)[:3000]
            if not clean_text:
                raise RuntimeError('لا يوجد نص صالح لتحويله إلى صوت.')
            speaker = speaker_id_from_name(self.voice)
            if speaker is None:
                raise RuntimeError('الصوت المختار غير موجود في مكتبة VoiceTuT المصرية. اختر صوتًا من القائمة.')
            status = voicetut_checkpoint_status()
            if not status["ready"]:
                raise RuntimeError(status["reason"] + ' أجبني نصيًا الآن، وأضف checkpoint محليًا عند رغبتك في تشغيل الصوت.')
            if self._cancelled.is_set() or self.isInterruptionRequested():
                raise InterruptedError('تم إيقاف الرد الصوتي.')
            fd, path = tempfile.mkstemp(suffix='.wav')
            os.close(fd)
            self.output_path = path
            from loky_speech import synthesize_voicetut
            pace = persona_speech_speed(PARTIAL_FEATURES.state, self.rate)
            synthesize_voicetut(clean_text, path, speaker=speaker, rate=self.rate, speed=pace)
            if self._cancelled.is_set() or self.isInterruptionRequested():
                raise InterruptedError('تم إيقاف الرد الصوتي.')
            if not os.path.isfile(path) or os.path.getsize(path) < 1024:
                raise RuntimeError('ملف VoiceTuT الناتج غير صالح أو فارغ.')
            self.file_ready.emit(path)
            self._emit_optional_arabic_alignment(path, clean_text)
        except InterruptedError:
            if path and os.path.exists(path):
                try: os.remove(path)
                except OSError: pass
        except Exception as error:
            if path and os.path.exists(path):
                try: os.remove(path)
                except OSError: pass
            if not self._cancelled.is_set():
                self.error_ready.emit(str(error))


class SingleSuggestionWorker(QThread):
    result_ready = Signal(bool, str)

    def __init__(self, project_dir, suggestion_id, status):
        super().__init__()
        self.project_dir = Path(project_dir)
        self.suggestion_id = suggestion_id
        self.status = status

    def run(self):
        try:
            if LOK.emergency_stopped and self.status == "accepted":
                self.result_ready.emit(False, "إيقاف الطوارئ مفعّل؛ لم يتم تطبيق التعديل.")
                return
            engine = SelfImprovementEngine(self.project_dir)
            ok, message = engine.update_suggestion_status(self.suggestion_id, self.status)
            self.result_ready.emit(bool(ok), str(message))
        except Exception as error:
            self.result_ready.emit(False, str(error))


class AcceptAllWorker(QThread):
    progress = Signal(str)
    batch_completed = Signal(dict)

    def __init__(self, project_dir):
        super().__init__()
        self.project_dir = Path(project_dir)

    def run(self):
        results = {"total": 0, "succeeded": 0, "failed": 0, "skipped": 0, "details": []}
        try:
            engine = SelfImprovementEngine(self.project_dir)
            pending = [item for item in engine.get_suggestions("pending")
                       if isinstance(item, dict) and item.get("id")]
            results["total"] = len(pending)
            if not pending:
                self.batch_completed.emit(results)
                return

            for index, item in enumerate(pending, 1):
                if LOK.emergency_stopped:
                    results["skipped"] += len(pending) - index + 1
                    results["details"].append({"title": "إيقاف الطوارئ", "ok": False, "message": "تم إيقاف بقية التعديلات."})
                    break
                title = str(item.get("title") or item.get("file") or item.get("id"))
                self.progress.emit(f"جاري تطبيق الاقتراح {index} من {len(pending)}: {title}")
                try:
                    ok, message = engine.update_suggestion_status(item["id"], "accepted")
                    if ok:
                        results["succeeded"] += 1
                    else:
                        results["failed"] += 1
                    results["details"].append({"title": title, "ok": bool(ok), "message": str(message)})
                except Exception as error:
                    results["failed"] += 1
                    results["details"].append({"title": title, "ok": False, "message": str(error)})

                # مهلة صغيرة لتقليل احتمال تجاوز حد عدد طلبات Groq في الدقيقة.
                if index < len(pending):
                    time.sleep(2.2)

        except Exception as error:
            results["failed"] += 1
            results["details"].append({"title": "خطأ عام", "ok": False, "message": str(error)})
        self.batch_completed.emit(results)


