"""Catalog feature: LOKY-155 (LOKY AI Podcast & Video Overview).

Podcast studio: two-voice dialogue scripts from study material, per-segment
speech synthesis, and best-effort stitching into a single audio file.

Honest degradation: without ffmpeg the per-segment files are kept and the
result reports ``stitched=False``; without any TTS engine a clear error is
raised instead of pretending an audio file exists.
"""
from __future__ import annotations
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

HOST_LABELS = {'المذيع', 'المقدم', 'المُقدّم', 'المضيف', 'هوست', 'host'}
EXPERT_LABELS = {'الخبير', 'المختص', 'الضيف', 'دكتور', 'دكتوره', 'دكتورة', 'expert'}

from luna_voice_profiles import DEFAULT_PODCAST_VOICES, VOICE_IDS, speaker_id_from_name

DEFAULT_VOICES = dict(DEFAULT_PODCAST_VOICES)

PODCAST_SYSTEM_PROMPT = (
    "أنت كاتب سكريبتات بودكاست عربي. حوّل المادة المُعطاة إلى حوار قصير بين «المذيع» و«الخبير».\n"
    "قواعد صارمة:\n"
    "1) كل سطر يبدأ بـ«المذيع:» أو «الخبير:» فقط.\n"
    "2) لا تضف أي معلومة غير موجودة في المادة المُعطاة.\n"
    "3) أسطر المذيع تنظيمية فقط (ترحيب، انتقال، ختام).\n"
    "4) اسأل باستمرار عن الخطوة التالية والسبب والمثال الموجود في المادة.\n"
    "5) من 6 إلى 10 أسطر، وكل سطر أقل من 700 حرف."
)

_TURN_RE = re.compile(r'^\s*([^:：]{1,24})\s*[:：]\s*(.+?)\s*$')


class PodcastStudioError(ValueError):
    """Raised when a script cannot be parsed or audio cannot be produced."""


def _role_for_label(label: str) -> str | None:
    cleaned = label.strip().strip('•-–*# ').lower()
    if cleaned in {x.lower() for x in HOST_LABELS}:
        return 'host'
    if cleaned in {x.lower() for x in EXPERT_LABELS}:
        return 'expert'
    return None


def parse_script(script: str) -> list[dict]:
    """Parse «المذيع: ...» / «الخبير: ...» lines into ordered turns."""
    turns: list[dict] = []
    for line in str(script or '').splitlines():
        match = _TURN_RE.match(line)
        if not match:
            continue
        role = _role_for_label(match.group(1))
        if role is None:
            continue
        text = match.group(2).strip()
        if text:
            turns.append({'role': role, 'text': text})
    if not turns:
        raise PodcastStudioError('لم يُعثر على أسطر حوار صالحة (المذيع/الخبير) في السكريبت.')
    return turns


def _chunks(source_text: str, size: int = 600) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', str(source_text or '')) if p.strip()]
    if not paragraphs:
        sentences = [s.strip() for s in re.split(r'(?<=[.!؟?])\s+', str(source_text or '')) if s.strip()]
        paragraphs = sentences
    chunks: list[str] = []
    for para in paragraphs:
        current = para
        while len(current) > size:
            cut = current.rfind('. ', 0, size)
            cut = cut + 1 if cut > size // 2 else size
            chunks.append(current[:cut].strip())
            current = current[cut:].strip()
        if current:
            chunks.append(current)
    return chunks


def build_podcast_script(title: str, source_text: str, llm=None,
                         max_turns: int = 12) -> dict:
    """Build a two-voice podcast script. ``llm`` is an optional ``str -> str``
    callable; its output is used only when it parses into valid turns, otherwise
    an offline composer builds turns strictly from the source text."""
    title = str(title or 'مادة دراسية').strip() or 'مادة دراسية'
    body = str(source_text or '').strip()
    if len(body) < 40:
        raise PodcastStudioError('المادة المُعطاة قصيرة جدًا لبناء بودكاست منها.')
    if llm is not None:
        try:
            raw = str(llm(body[:9000]) or '')
            turns = parse_script(raw)
            if len(turns) >= 4:
                return {'title': title, 'mode': 'llm', 'turns': turns[:max_turns]}
        except PodcastStudioError:
            pass
        except Exception:
            pass
    chunks = _chunks(body)[:max(2, max_turns - 2)]
    turns: list[dict] = [{'role': 'host', 'text': f'مرحبًا بكم. في هذه الحلقة نستعرض مادة «{title}» بالحوار والتبسيط.'}]
    for index, chunk in enumerate(chunks):
        turns.append({'role': 'expert', 'text': chunk})
        if index < len(chunks) - 1:
            turns.append({'role': 'host', 'text': 'نكمل الجزء التالي من نفس المادة.'})
    turns.append({'role': 'host', 'text': 'وهنا نصل إلى نهاية هذه الحلقة؛ راجع الملف الأصلي للتفاصيل الكاملة.'})
    return {'title': title, 'mode': 'offline', 'turns': turns[:max_turns]}


def script_text(pack: dict) -> str:
    labels = {'host': 'المذيع', 'expert': 'الخبير'}
    return '\n\n'.join(f"{labels.get(t['role'], t['role'])}: {t['text']}" for t in pack.get('turns', []))


def _ffmpeg_path() -> str | None:
    return shutil.which('ffmpeg')


def _run_voicetut_tts(text: str, voice: str, rate: str, target: Path) -> None:
    from loky_speech import synthesize_voicetut

    speaker = speaker_id_from_name(voice)
    if speaker is None:
        raise PodcastStudioError("صوت البودكاست غير موجود في كتالوج VoiceTuT المصري.")
    synthesize_voicetut(text, str(target), speaker=speaker, rate=rate)


def synthesize_podcast(turns: list[dict], out_dir: str | Path, title: str = 'بودكاست',
                       voices: dict | None = None, tts=None, rate: str = '-5%') -> dict:
    """Synthesize each turn to an audio segment, then try stitching with ffmpeg.

    ``tts`` is an optional callable ``(text, voice, rate, target_path) -> None``
    for tests and alternative engines. Without ffmpeg the segments stay as
    separate files and ``stitched`` is False.
    """
    clean_turns = [t for t in (turns or []) if isinstance(t, dict) and str(t.get('text', '')).strip()]
    if not clean_turns:
        raise PodcastStudioError('لا توجد مقاطع نصية لتوليدها صوتيًا.')
    chosen = dict(DEFAULT_VOICES)
    if voices:
        for role in ('host', 'expert'):
            if str(voices.get(role, '')).strip():
                chosen[role] = str(voices[role]).strip()
    for role in ("host", "expert"):
        if chosen[role] not in VOICE_IDS:
            raise PodcastStudioError(f"صوت {role} غير معروف في كتالوج VoiceTuT المصري.")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = f'{datetime.now():%Y%m%d_%H%M%S}'
    safe = re.sub(r'[\\/:*?"<>|]+', '_', str(title))[:60] or 'podcast'
    segments: list[Path] = []
    for index, turn in enumerate(clean_turns):
        target = out_dir / f'podcast_{safe}_{stamp}_{index:02d}_{turn["role"]}.wav'
        if tts is not None:
            try:
                tts(turn['text'], chosen[turn['role']], rate, target)
            except PodcastStudioError:
                for seg in segments:
                    seg.unlink(missing_ok=True)
                raise
            except Exception as exc:
                for seg in segments:
                    seg.unlink(missing_ok=True)
                raise PodcastStudioError(f'تعذّر توليد الصوت (حصلت {type(exc).__name__}).') from exc
        else:
            try:
                _run_voicetut_tts(turn['text'], chosen[turn['role']], rate, target)
            except Exception as exc:
                for seg in segments:
                    seg.unlink(missing_ok=True)
                raise PodcastStudioError(
                    f'تعذّر توليد الصوت المصري المحلي (حصلت {type(exc).__name__}). '
                    'تحقق من تثبيت VoiceTuT ومسار checkpoint المحلي.'
                ) from exc
        if not (target.is_file() and target.stat().st_size > 0):
            for seg in segments:
                seg.unlink(missing_ok=True)
            raise PodcastStudioError('لم يُنتج محرك الصوت ملفًا صالحًا.')
        segments.append(target)
    ffmpeg = _ffmpeg_path()
    if ffmpeg:
        final = out_dir / f'podcast_{safe}_{stamp}.wav'
        list_file = out_dir / f'podcast_{safe}_{stamp}_list.txt'
        try:
            list_file.write_text(''.join(f"file '{seg.as_posix()}'\n" for seg in segments), encoding='utf-8')
            proc = subprocess.run([ffmpeg, '-y', '-f', 'concat', '-safe', '0', '-i', str(list_file),
                                   '-c', 'copy', str(final)], capture_output=True, timeout=180)
            if proc.returncode == 0 and final.is_file() and final.stat().st_size > 0:
                list_file.unlink(missing_ok=True)
                return {'audio': final, 'segments': segments, 'stitched': True,
                        'turns': len(clean_turns), 'title': str(title)}
        except (OSError, subprocess.SubprocessError):
            pass
        finally:
            list_file.unlink(missing_ok=True)
    return {'audio': None, 'segments': segments, 'stitched': False,
            'turns': len(clean_turns), 'title': str(title)}


def describe_podcast(pack: dict, audio_pack: dict) -> str:
    parts = [f"بودكاست «{audio_pack.get('title', pack.get('title', ''))}» — {audio_pack.get('turns', 0)} مقطعًا حواريًا."]
    if audio_pack.get('stitched'):
        parts.append('تم دمج المقاطع في ملف صوتي واحد.')
    elif audio_pack.get('segments'):
        parts.append(f"لم يُعثر على ffmpeg على الجهاز؛ حُفظت {len(audio_pack['segments'])} مقاطع WAV منفصلة "
                     'وتُشغَّل بالترتيب. لتشغيل ملف واحد ثبّت ffmpeg ثم أعد المحاولة.')
    if pack.get('mode') == 'offline':
        parts.append('السكريبت بُني محليًا من نص المادة نفسها دون نموذج ذكاء اصطناعي.')
    return '\n'.join(parts)
