"""Audio studio: trim / volume / speed effects on audio files.

Pure-stdlib WAV engine (16-bit PCM) so it works with no external dependencies.
Other formats (mp3, m4a...) are decoded through ffmpeg when it exists; without
ffmpeg the error clearly states the requirement instead of pretending success.
Speed change resamples the waveform, so the pitch shifts with it — this is
stated honestly in the result description.
"""
from __future__ import annotations
import array
import shutil
import subprocess
import wave
from datetime import datetime
from pathlib import Path


class AudioStudioError(ValueError):
    """Raised when audio cannot be read or processed."""


def _ffmpeg_path() -> str | None:
    return shutil.which('ffmpeg')


def _ffprobe_path() -> str | None:
    return shutil.which('ffprobe')


def _clamp16(value: float) -> int:
    return max(-32768, min(32767, int(value)))


def probe_audio(path: str | Path) -> dict:
    """Return format/duration facts. WAV natively, other formats via ffprobe."""
    src = Path(path)
    if not src.is_file():
        raise AudioStudioError(f'الملف غير موجود: {src.name}')
    if src.suffix.lower() == '.wav':
        try:
            with wave.open(str(src), 'rb') as handle:
                frames = handle.getnframes()
                rate = handle.getframerate()
                return {'format': 'wav', 'duration_s': frames / rate if rate else 0.0,
                        'channels': handle.getnchannels(), 'rate': rate,
                        'sample_width': handle.getsampwidth()}
        except wave.Error as exc:
            raise AudioStudioError(f'ملف WAV غير مدعوم ({exc}). الصيغ المدعومة محليًا: WAV PCM 16-bit.') from exc
    ffprobe = _ffprobe_path()
    if not ffprobe:
        raise AudioStudioError(f'قراءة {src.suffix} تحتاج ffprobe (جزء من ffmpeg). '
                               'الصيغة المدعومة محليًا بدون ffmpeg: WAV PCM 16-bit.')
    try:
        proc = subprocess.run([ffprobe, '-v', 'error', '-show_entries', 'format=duration,format_name',
                               '-of', 'default=noprint_wrappers=1', str(src)],
                              capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        raise AudioStudioError(f'تعذّر تحليل الملف: {exc}') from exc
    facts: dict = {'format': src.suffix.lstrip('.').lower(), 'duration_s': 0.0, 'channels': None, 'rate': None}
    for line in (proc.stdout or '').splitlines():
        if line.startswith('duration='):
            try:
                facts['duration_s'] = float(line.split('=', 1)[1])
            except ValueError:
                pass
        elif line.startswith('format_name='):
            facts['format'] = line.split('=', 1)[1].strip().split(',')[0]
    return facts


def _decode_to_wav(src: Path, work_dir: Path) -> Path:
    ffmpeg = _ffmpeg_path()
    if not ffmpeg:
        raise AudioStudioError(f'معالجة {src.suffix} تحتاج ffmpeg على الجهاز. '
                               'الصيغة المدعومة محليًا بدون ffmpeg: WAV PCM 16-bit.')
    target = work_dir / f'_decode_{datetime.now():%Y%m%d_%H%M%S%f}.wav'
    try:
        proc = subprocess.run([ffmpeg, '-y', '-i', str(src), str(target)],
                              capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as exc:
        raise AudioStudioError(f'تعذّر تحويل الملف عبر ffmpeg: {exc}') from exc
    if proc.returncode != 0 or not (target.is_file() and target.stat().st_size > 0):
        target.unlink(missing_ok=True)
        raise AudioStudioError('فشل تحويل الملف إلى WAV عبر ffmpeg.')
    return target


def _read_wav(src: Path) -> tuple[wave.Wave_read, array.array]:
    handle = wave.open(str(src), 'rb')
    if handle.getsampwidth() != 2:
        width = handle.getsampwidth()
        handle.close()
        raise AudioStudioError(f'عرض العينة {width * 8}-bit غير مدعوم محليًا. '
                               'المدعوم: WAV PCM 16-bit (أو ثبّت ffmpeg للتحويل التلقائي).')
    raw = handle.readframes(handle.getnframes())
    samples = array.array('h')
    samples.frombytes(raw)
    return handle, samples


def _write_wav(target: Path, params_from, samples: array.array) -> None:
    with wave.open(str(target), 'wb') as out:
        out.setnchannels(params_from.getnchannels())
        out.setsampwidth(params_from.getsampwidth())
        out.setframerate(params_from.getframerate())
        out.writeframes(samples.tobytes())


def _apply_effect(src: Path, transform, out_dir: str | Path, label: str) -> dict:
    """Shared pipeline: decode if needed, transform samples, write result."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    decoded: Path | None = None
    src = Path(src)
    try:
        if src.suffix.lower() != '.wav':
            decoded = _decode_to_wav(src, out_dir)
            source = decoded
        else:
            source = src
        handle, samples = _read_wav(source)
        try:
            new_samples, note = transform(handle, samples)
            stamp = f'{datetime.now():%Y%m%d_%H%M%S}'
            target = out_dir / f'{label}_{stamp}.wav'
            _write_wav(target, handle, new_samples)
            rate = handle.getframerate() or 1
            return {'output': target, 'duration_s': len(new_samples) // handle.getnchannels() / rate,
                    'note': note}
        finally:
            handle.close()
    finally:
        if decoded is not None:
            decoded.unlink(missing_ok=True)


def trim_audio(src: str | Path, out_dir: str | Path, start_s: float, end_s: float) -> dict:
    src = Path(src)
    start_s, end_s = float(start_s), float(end_s)
    if not (0 <= start_s < end_s):
        raise AudioStudioError('حدود القص غير صحيحة: البداية يجب أن تكون أقل من النهاية وأكبر من صفر.')
    probe = probe_audio(src)
    if probe.get('duration_s') and end_s > probe['duration_s'] + 0.5:
        raise AudioStudioError(f"النهاية ({end_s:g}s) تتجاوز مدة الملف ({probe['duration_s']:.1f}s).")

    def transform(handle, samples):
        channels = handle.getnchannels()
        rate = handle.getframerate()
        begin = int(start_s * rate) * channels
        finish = min(int(end_s * rate) * channels, len(samples))
        if begin >= len(samples):
            raise AudioStudioError('البداية تتجاوز مدة الملف.')
        return samples[begin:finish], ''

    return _apply_effect(src, transform, out_dir, 'audio_trim')


def change_volume(src: str | Path, out_dir: str | Path, factor: float) -> dict:
    factor = float(factor)
    if not (0.1 <= factor <= 4.0):
        raise AudioStudioError('معامل الصوت يجب أن يكون بين 0.1 و 4.0.')

    def transform(handle, samples):
        scaled = array.array('h', (_clamp16(x * factor) for x in samples))
        return scaled, ''

    return _apply_effect(src, transform, out_dir, 'audio_volume')


def change_speed(src: str | Path, out_dir: str | Path, factor: float) -> dict:
    factor = float(factor)
    if not (0.25 <= factor <= 4.0):
        raise AudioStudioError('معامل السرعة يجب أن يكون بين 0.25 و 4.0.')

    def transform(handle, samples):
        channels = handle.getnchannels()
        count = len(samples) // channels
        if count < 2:
            return samples, ''
        new_count = max(2, int(count / factor))
        result = array.array('h', bytes(2 * new_count * channels))
        for i in range(new_count):
            pos = i * factor
            left = int(pos)
            right = min(left + 1, count - 1)
            frac = pos - left
            for ch in range(channels):
                a = samples[left * channels + ch]
                b = samples[right * channels + ch]
                result[i * channels + ch] = _clamp16(a + (b - a) * frac)
        note = 'ملاحظة: تغيير السرعة هنا يعيد أخذ العينات، لذا تتغير طبقة الصوت معه.'
        return result, note

    return _apply_effect(src, transform, out_dir, 'audio_speed')


def describe_audio_result(op: str, result: dict) -> str:
    name = {'trim': 'قص', 'volume': 'مستوى الصوت', 'speed': 'السرعة'}.get(op, op)
    lines = [f"تم تنفيذ عملية «{name}» — المدة الناتجة {result['duration_s']:.1f} ثانية."]
    if result.get('note'):
        lines.append(result['note'])
    return '\n'.join(lines)
