# -*- coding: utf-8 -*-
"""استوديو الفيديو (النظام 9 — media_studio): تحليل مقاطع + تحويل صيغ موسّع.

يستكمل استوديو الصوت: التحليل الحاوي الصافي يأتي من analyze_video_file
(ISO-BMFF بلا FFmpeg ولا شبكة)، وخلاصته العربية تصف النتيجة مباشرة.

التحويل الموسّع يعمل بنظام «خطة ثم تنفيذ»:
- plan_conversion / plan_frame_extraction تبني خطة كاملة (الأداة، الأمر، الهدف)
  وتعمل حتى بغياب الأداة — وعند الغياب ترسل رسالة إرشادية بأمر تثبيت Windows
  (winget) وخطوة تحقق، بدل ادعاء نجاح لم يحدث.
- execute_conversion / execute_frame_extraction تنفّذان فقط عندما تكون الأداة
  متاحة فعلًا (ويُمكن حقن runner للاختبارات).
قراءة محلية فقط: لا شبكة، ولا بيانات محادثة، ولا حذف للملف الأصلي.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

from loky_media_study_tools import analyze_video_file


class VideoStudioError(ValueError):
    """خطأ استوديو الفيديو — الرسالة إرشادية وقابلة للعرض مباشرة."""


FFMPEG_WINGET_COMMAND = 'winget install --id Gyan.FFmpeg -e'
LIBREOFFICE_WINGET_COMMAND = 'winget install --id TheDocumentFoundation.LibreOffice -e'
FFMPEG_VERIFY_STEP = 'بعد التثبيت افتح نافذة أوامر جديدة وتحقق بـ: ffmpeg -version'
LIBREOFFICE_VERIFY_STEP = 'بعد التثبيت افتح نافذة أوامر جديدة وتحقق بـ: soffice --version'

VIDEO_AUDIO_TARGETS = frozenset({'mp3', 'm4a', 'wav', 'aac', 'opus', 'flac', 'ogg'})
FFMPEG_VIDEO_TARGETS = frozenset({'mp4', 'mkv', 'webm', 'mov', 'avi', 'gif'})
LIBREOFFICE_TARGETS = frozenset({'pdf', 'docx', 'txt', 'html', 'odt', 'epub'})
MAX_FRAME_STAMPS = 24


def ffmpeg_missing_message() -> str:
    return (f'العملية تحتاج ffmpeg على الجهاز ولم يُعثر عليه في PATH. '
            f'ثبّته على Windows بـ: {FFMPEG_WINGET_COMMAND} — {FFMPEG_VERIFY_STEP}')


def libreoffice_missing_message() -> str:
    return (f'تحويل المستندات يحتاج LibreOffice (soffice) على الجهاز ولم يُعثر عليه. '
            f'ثبّته على Windows بـ: {LIBREOFFICE_WINGET_COMMAND} — {LIBREOFFICE_VERIFY_STEP}')


def _norm_target(target: str) -> str:
    return str(target or '').strip().lstrip('.').lower()


def route_target(target: str) -> str:
    t = _norm_target(target)
    if t in VIDEO_AUDIO_TARGETS or t in FFMPEG_VIDEO_TARGETS:
        return 'ffmpeg'
    if t in LIBREOFFICE_TARGETS:
        return 'libreoffice'
    supported = ", ".join(sorted(VIDEO_AUDIO_TARGETS | FFMPEG_VIDEO_TARGETS | LIBREOFFICE_TARGETS))
    raise VideoStudioError(f'صيغة الهدف غير مدعومة: {target}. المدعوم: {supported}.')


def describe_video_result(result: Any) -> str:
    """خلاصة عربية من مخرجات analyze_video_file — للعرض المباشر في المحادثة."""
    if not isinstance(result, dict):
        return 'لا توجد نتيجة تحليل لعرضها.'
    lines: list[str] = []
    duration = result.get('duration_seconds')
    width = result.get('width')
    height = result.get('height')
    dims = f'{width}×{height}' if width and height else 'غير معروفة'
    dur = f'{duration} ثانية' if isinstance(duration, (int, float)) else 'غير معروفة'
    lines.append(f'الحاوية: {result.get("format", "غير معروفة")} — المدة: {dur} — الأبعاد: {dims}')
    codecs = result.get('codecs') or []
    if codecs:
        labels = ", ".join(str(c.get("label") or c.get("fourcc") or "?") for c in codecs if isinstance(c, dict))
        lines.append(f'الترميزات: {labels}')
    brands = result.get('brands') or []
    if brands:
        lines.append(f'العلامات: {", ".join(str(b) for b in brands[:8])}')
    note = str(result.get('note') or '').strip()
    if note:
        lines.append(note)
    return '\n'.join(lines)


def analyze_clip(path: str | Path) -> dict[str, Any]:
    """تحليل حاوي كامل + خلاصة عربية — نفس بيانات analyze_video_file مع مفتاح summary_ar."""
    result = analyze_video_file(path)
    if isinstance(result, dict):
        result['summary_ar'] = describe_video_result(result)
    return result


def plan_conversion(source: str | Path, target_format: str,
                    which: Callable[[str], str | None] | None = None) -> dict[str, Any]:
    """خطة تحويل كاملة — تعمل بغياب الأداة مع رسالة إرشادية (winget + خطوة تحقق)."""
    src = Path(source)
    tool = route_target(target_format)
    t = _norm_target(target_format)
    finder = which or shutil.which
    if tool == "ffmpeg":
        tool_path = finder('ffmpeg')
        args = ['-y', '-i', str(src)]
        if t in VIDEO_AUDIO_TARGETS:
            args.append('-vn')  # استخراج الصوت فقط من المقطع
        target_path = src.with_suffix(f'.{t}')
        args.append(str(target_path))
        command = [tool_path or 'ffmpeg', *args]
        available = tool_path is not None
        guidance = '' if available else ffmpeg_missing_message()
    else:
        tool_path = finder('soffice')
        target_path = src.with_suffix(f'.{t}')
        command = [tool_path or 'soffice', '--headless', '--convert-to', t,
                   '--outdir', str(src.parent), str(src)]
        available = tool_path is not None
        guidance = '' if available else libreoffice_missing_message()
    return {
        'ok': True,
        'tool': tool,
        'source': str(src),
        'target_path': str(target_path),
        'target_format': t,
        'available': available,
        'command': command,
        'guidance_ar': guidance,
    }


def execute_conversion(plan: dict[str, Any],
                       runner: Callable[..., Any] | None = None) -> dict[str, Any]:
    """ينفّذ خطة محوّل جاهزة — يرفع VideoStudioError برسالة إرشادية عند غياب الأداة."""
    if not isinstance(plan, dict) or 'command' not in plan:
        raise VideoStudioError('خطة التحويل غير صالحة — مرّر مخرجات plan_conversion.')
    if not plan.get('available'):
        raise VideoStudioError(str(plan.get('guidance_ar') or 'الأداة غير متاحة على الجهاز.'))
    run = runner or (lambda cmd: subprocess.run(cmd, capture_output=True, timeout=1800))
    try:
        proc = run(plan['command'])
    except Exception as exc:
        raise VideoStudioError(f'تعذّر تشغيل {plan.get("tool")}: {type(exc).__name__}: {exc}') from exc
    returncode = getattr(proc, 'returncode', 1)
    if returncode != 0:
        stderr = ''
        err = getattr(proc, 'stderr', None)
        if isinstance(err, bytes):
            stderr = err.decode('utf-8', 'replace')
        elif isinstance(err, str):
            stderr = err
        tail = stderr.strip().splitlines()[-1] if stderr.strip() else 'بلا مخرجات خطأ'
        raise VideoStudioError(f'فشل التحويل عبر {plan.get("tool")} (رمز {returncode}): {tail[:200]}')
    target_path = plan.get('target_path') or ''
    if target_path and not Path(target_path).is_file():
        raise VideoStudioError(f'الأداة انتهت بلا خطأ لكن ملف الهدف لم يُنشأ: {target_path}')
    return {'ok': True, 'tool': plan.get('tool'), 'target_path': target_path}


def plan_frame_extraction(source: str | Path, timestamps: list[Any],
                          out_dir: str | Path | None = None,
                          which: Callable[[str], str | None] | None = None) -> dict[str, Any]:
    """خطة استخراج إطارات عبر ffmpeg — بلا تنفيذ؛ الغياب يرجع رسالة إرشادية."""
    src = Path(source)
    stamps: list[float] = []
    for raw in list(timestamps or [])[:MAX_FRAME_STAMPS]:
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        if value >= 0:
            stamps.append(round(value, 3))
    if not stamps:
        raise VideoStudioError('لا أزمنة صالحة لاستخراج الإطارات (أعطِ أزمنة بالثواني ≥ 0).')
    finder = which or shutil.which
    tool_path = finder('ffmpeg')
    out_base = Path(out_dir) if out_dir else src.parent / 'frames'
    commands = []
    for idx, stamp in enumerate(stamps, start=1):
        frame_path = out_base / f"frame_{idx:03d}_{str(stamp).replace('.', '_')}s.png"
        commands.append([tool_path or "ffmpeg", "-y", "-ss", str(stamp), "-i", str(src),
                         "-frames:v", "1", str(frame_path)])
    available = tool_path is not None
    return {
        'ok': True,
        'tool': 'ffmpeg',
        'source': str(src),
        'planned_frames': len(commands),
        'available': available,
        'commands': commands,
        'guidance_ar': '' if available else ffmpeg_missing_message(),
    }


def execute_frame_extraction(plan: dict[str, Any],
                             runner: Callable[..., Any] | None = None) -> dict[str, Any]:
    """ينفّذ خطة استخراج إطارات جاهزة — يرفع VideoStudioError عند غياب الأداة."""
    if not isinstance(plan, dict) or 'commands' not in plan:
        raise VideoStudioError('خطة الاستخراج غير صالحة — مرّر مخرجات plan_frame_extraction.')
    if not plan.get('available'):
        raise VideoStudioError(str(plan.get('guidance_ar') or 'ffmpeg غير متاح على الجهاز.'))
    run = runner or (lambda cmd: subprocess.run(cmd, capture_output=True, timeout=600))
    produced = 0
    for command in plan['commands']:
        try:
            proc = run(command)
        except Exception as exc:
            raise VideoStudioError(f'تعذّر تشغيل ffmpeg لاستخراج الإطار: {exc}') from exc
        if getattr(proc, 'returncode', 1) != 0:
            raise VideoStudioError(f'فشل استخراج إطار عند {command[2]} ثانية.')
        frame_path = Path(command[-1])
        if frame_path.is_file():
            produced += 1
    return {'ok': True, 'extracted': produced, 'planned': plan.get('planned_frames')}


def describe_conversion_plan(plan: Any) -> str:
    """سطران للعرض: الأداة والهدف، ثم حالة التوفر أو الرسالة الإرشادية."""
    if not isinstance(plan, dict):
        return 'لا خطة عرض.'
    lines = [f"أداة التحويل: {plan.get('tool', '?')} — الهدف: {plan.get('target_path', '?')}"]
    if plan.get('available'):
        lines.append('الأداة متاحة — نفّذ عبر execute_conversion.')
    else:
        lines.append(str(plan.get('guidance_ar') or 'الأداة غير متاحة.'))
    return '\n'.join(lines)


def _run() -> int:
    """فحص ذاتي بلا أدوات خارجية: تخطيط بغياب ffmpeg + خلاصة تحليل مزيفة."""
    fake = {"format": "mp4-container", "brands": ["isom"], "duration_seconds": 12.5,
            "width": 1920, "height": 1080,
            "codecs": [{"fourcc": "avc1", "label": "H.264"}],
            "analysis": "container_only", "note": "تحليل حاوية فقط."}
    summary = describe_video_result(fake)
    plan = plan_conversion('clip.mp4', 'mp3', which=lambda name: None)
    frames = plan_frame_extraction('clip.mp4', [1.0, 'x', 5.25], which=lambda name: None)
    checks = {
        'summary_has_dims': '1920×1080' in summary,
        'summary_has_codec': 'H.264' in summary,
        'plan_guidance_winget': 'winget' in plan['guidance_ar'] and plan['available'] is False,
        'plan_audio_flag': '-vn' in plan['command'],
        'frames_invalid_dropped': frames['planned_frames'] == 2,
        'frames_guidance': 'ffmpeg -version' in frames['guidance_ar'],
    }
    print('lok_video_studio self-check:', checks)
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(_run())