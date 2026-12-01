"""Phase 6 batch 2 — استوديو المؤثرات الصوتية + أصوات البودكاست + فحص الميكروفون."""
from __future__ import annotations

import array
import sys
import wave
from pathlib import Path

import pytest

for _p in (str(Path(__file__).resolve().parent.parent / "modules" / "study"),
           str(Path(__file__).resolve().parent.parent / "modules" / "core"),
           str(Path(__file__).resolve().parent.parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import lok_audio_studio as studio
from lok_audio_studio import (AudioStudioError, change_speed, change_volume, describe_audio_result,
                              probe_audio, trim_audio)

MAIN_PY = (Path(__file__).resolve().parent.parent / "main.py").read_text(encoding="utf-8")


def _write_tone_wav(path: Path, seconds: float = 1.0, rate: int = 8000, channels: int = 1,
                    amplitude: int = 8000) -> Path:
    total = int(seconds * rate)
    samples = array.array('h')
    for i in range(total):
        value = amplitude * (1 if (i // (rate // 10)) % 2 == 0 else -1)
        for _ in range(channels):
            samples.append(value)
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(samples.tobytes())
    return path


# ---------- probe ----------

def test_probe_audio_wav_facts(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=1.0)
    facts = probe_audio(wav)
    assert facts['format'] == 'wav'
    assert abs(facts['duration_s'] - 1.0) < 0.05
    assert facts['channels'] == 1 and facts['rate'] == 8000


def test_probe_audio_missing_file_raises(tmp_path):
    with pytest.raises(AudioStudioError):
        probe_audio(tmp_path / "nope.wav")


def test_probe_audio_non_wav_without_ffprobe_is_honest(tmp_path, monkeypatch):
    fake = tmp_path / "song.mp3"
    fake.write_bytes(b"not really audio")
    monkeypatch.setattr(studio, "_ffprobe_path", lambda: None)
    with pytest.raises(AudioStudioError) as err:
        probe_audio(fake)
    assert 'ffprobe' in str(err.value)


# ---------- trim ----------

def test_trim_audio_keeps_requested_window(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=2.0)
    done = trim_audio(wav, tmp_path, 0.5, 1.0)
    out = done['output']
    assert out.is_file() and out.stat().st_size > 0
    with wave.open(str(out), 'rb') as handle:
        assert abs(handle.getnframes() / handle.getframerate() - 0.5) < 0.05


def test_trim_audio_rejects_bad_bounds(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=1.0)
    with pytest.raises(AudioStudioError):
        trim_audio(wav, tmp_path, 0.8, 0.5)
    with pytest.raises(AudioStudioError):
        trim_audio(wav, tmp_path, 0.0, 99.0)


# ---------- volume ----------

def test_volume_up_amplifies(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=0.5, amplitude=2000)
    done = change_volume(wav, tmp_path, 2.0)
    with wave.open(str(done['output']), 'rb') as handle:
        samples = array.array('h')
        samples.frombytes(handle.readframes(handle.getnframes()))
    assert max(abs(x) for x in samples) == 4000


def test_volume_clamps_at_full_scale(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=0.2, amplitude=20000)
    done = change_volume(wav, tmp_path, 4.0)
    with wave.open(str(done['output']), 'rb') as handle:
        samples = array.array('h')
        samples.frombytes(handle.readframes(handle.getnframes()))
    assert max(abs(x) for x in samples) >= 32767 and min(samples) >= -32768


def test_volume_rejects_out_of_range_factor(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=0.2)
    with pytest.raises(AudioStudioError):
        change_volume(wav, tmp_path, 10.0)


# ---------- speed ----------

def test_speed_up_shortens_duration(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=1.0)
    done = change_speed(wav, tmp_path, 2.0)
    assert abs(done['duration_s'] - 0.5) < 0.05
    with wave.open(str(done['output']), 'rb') as handle:
        assert handle.getframerate() == 8000 and handle.getnchannels() == 1


def test_speed_note_is_honest(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=1.0)
    done = change_speed(wav, tmp_path, 1.5)
    assert 'طبقة الصوت' in done['note']


# ---------- non-wav with ffmpeg ----------

def test_non_wav_without_ffmpeg_raises_clear_error(tmp_path, monkeypatch):
    fake = tmp_path / "song.mp3"
    fake.write_bytes(b"fake mp3")
    monkeypatch.setattr(studio, "_ffmpeg_path", lambda: None)
    with pytest.raises(AudioStudioError) as err:
        change_volume(fake, tmp_path, 1.5)
    assert 'ffmpeg' in str(err.value)


def test_non_wav_decodes_via_ffmpeg_then_processes(tmp_path, monkeypatch):
    fake = tmp_path / "song.mp3"
    fake.write_bytes(b"fake mp3")
    decoded = _write_tone_wav(tmp_path / "_decoded.wav", seconds=0.5)

    def fake_decode(src, work_dir):
        return decoded

    monkeypatch.setattr(studio, "_ffmpeg_path", lambda: "/usr/bin/ffmpeg")
    monkeypatch.setattr(studio, "_decode_to_wav", fake_decode)
    done = change_volume(fake, tmp_path, 1.0)
    assert done['output'].is_file()


# ---------- describe ----------

def test_describe_audio_result_arabic():
    text = describe_audio_result('trim', {'duration_s': 12.5, 'note': ''})
    assert 'قص' in text and '12.5' in text


# ---------- main.py wiring guards ----------

def test_main_imports_audio_studio():
    assert "from lok_audio_studio import (AudioStudioError, probe_audio, trim_audio, change_volume, change_speed," in MAIN_PY


def test_main_audio_modes():
    for mode in ("elif self.mode == 'audio_trim':", "elif self.mode == 'audio_volume':",
                 "elif self.mode == 'audio_speed':"):
        assert mode in MAIN_PY
    assert "trim_audio(src_path, media_tools.output_dir," in MAIN_PY


def test_main_audio_commands():
    assert r'(?:اقص|قص)\s+الصوت\s+من' in MAIN_PY
    assert r'ارفع\s+الصوت' in MAIN_PY and r'خفّف|خفف' in MAIN_PY
    assert r'سرّع|سرع' in MAIN_PY and r'بطّئ|بطئ' in MAIN_PY
    assert "_launch_media_study('audio_trim', {**audio_payload" in MAIN_PY
    assert "أرفق ملفًا صوتيًا أولًا" in MAIN_PY


def test_main_audio_payload_from_attachments():
    assert "audio_docs = [x for x in attached_files if x.get('kind') == 'audio']" in MAIN_PY
    assert "audio_payload['path'] = str(audio_docs[0].get('path') or '')" in MAIN_PY


def test_main_podcast_uses_saved_voices():
    assert "podcast_voices" in MAIN_PY
    assert "voices=saved_podcast_voices" in MAIN_PY
    assert "صوت\\s+مذيع\\s+البودكاست" in MAIN_PY and "صوت\\s+خبير\\s+البودكاست" in MAIN_PY


def test_main_mic_check_command():
    assert 'افحص|فحص' in MAIN_PY and 'الميكروفون$' in MAIN_PY
    assert "sd.query_devices(default_input)" in MAIN_PY
    assert "الفعلية تحتاج اختبار تسجيل حقيقي" in MAIN_PY
