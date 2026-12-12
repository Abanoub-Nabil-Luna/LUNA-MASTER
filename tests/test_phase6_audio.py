"""Phase 6 batch 2 — استوديو المؤثرات الصوتية + أصوات البودكاست + فحص الميكروفون."""
from __future__ import annotations

import array
import re
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

for _p in (str(Path(__file__).resolve().parent.parent / "modules" / "study"),
           str(Path(__file__).resolve().parent.parent / "modules" / "core"),
           str(Path(__file__).resolve().parent.parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import lok_audio_studio as studio
from lok_audio_studio import (AudioStudioError, change_speed, change_volume, concat_wav,
                              describe_audio_result, normalize_volume, probe_audio, save_srt,
                              transcript_to_srt, trim_audio)

MAIN_PY = (Path(__file__).resolve().parent.parent / "main.py").read_text(encoding="utf-8")
# عمال الخلفية مستخرجة (المرحلة الثالثة): أجسام Workers تعيش في background.py
WORKERS_PY = (Path(__file__).resolve().parent.parent / "modules" / "workers" / "background.py").read_text(encoding="utf-8")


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


# ---------- normalize ----------

def test_normalize_amplifies_quiet_file(tmp_path):
    wav = _write_tone_wav(tmp_path / "quiet.wav", seconds=0.5, amplitude=800)
    done = normalize_volume(wav, tmp_path)
    with wave.open(str(done['output']), 'rb') as handle:
        samples = array.array('h')
        samples.frombytes(handle.readframes(handle.getnframes()))
    peak = max(abs(x) for x in samples)
    assert peak > 800 and peak <= 32768
    assert 'معامل التطبيع' in done['note']


def test_normalize_leaves_silence_untouched(tmp_path):
    path = tmp_path / "silence.wav"
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(8000)
        out.writeframes(b"\x00\x00" * 8000)
    done = normalize_volume(path, tmp_path)
    assert 'صامت' in done['note']


def test_normalize_rejects_bad_target(tmp_path):
    wav = _write_tone_wav(tmp_path / "tone.wav", seconds=0.2)
    with pytest.raises(AudioStudioError):
        normalize_volume(wav, tmp_path, target_rms=5.0)


# ---------- concat ----------

def test_concat_wav_joins_files(tmp_path):
    a = _write_tone_wav(tmp_path / "a.wav", seconds=0.5)
    b = _write_tone_wav(tmp_path / "b.wav", seconds=0.5)
    done = concat_wav([a, b], tmp_path)
    assert abs(done['duration_s'] - 1.0) < 0.05 and done['count'] == 2
    with wave.open(str(done['output']), 'rb') as handle:
        assert handle.getnframes() == 8000


def test_concat_rejects_single_file(tmp_path):
    a = _write_tone_wav(tmp_path / "a.wav", seconds=0.2)
    with pytest.raises(AudioStudioError):
        concat_wav([a], tmp_path)


def test_concat_rejects_mismatched_params(tmp_path):
    a = _write_tone_wav(tmp_path / "a.wav", seconds=0.2, rate=8000)
    b = _write_tone_wav(tmp_path / "b.wav", seconds=0.2, rate=16000)
    with pytest.raises(AudioStudioError):
        concat_wav([a, b], tmp_path)


def test_concat_rejects_non_wav_without_ffmpeg(tmp_path):
    a = _write_tone_wav(tmp_path / "a.wav", seconds=0.2)
    mp3 = tmp_path / "b.mp3"; mp3.write_bytes(b"fake")
    with pytest.raises(AudioStudioError) as err:
        concat_wav([a, mp3], tmp_path)
    assert 'WAV' in str(err.value)


# ---------- srt ----------

def test_transcript_to_srt_builds_blocks():
    transcript = "[00:00:05] أهلًا بكم\n[00:00:12] اليوم نتحدث عن الذاكرة"
    srt = transcript_to_srt(transcript)
    assert "1\n00:00:05,000 --> 00:00:12,000" in srt
    assert "2\n00:00:12,000 --> 00:00:16,000" in srt
    assert "اليوم نتحدث عن الذاكرة" in srt


def test_transcript_to_srt_rejects_lines_without_stamps():
    with pytest.raises(AudioStudioError):
        transcript_to_srt("نص بلا طوابع زمنية إطلاقًا")


def test_save_srt_writes_file(tmp_path):
    path = save_srt("[00:01:02] سطر تجريبي", tmp_path, title="محاضرة: تجربة")
    assert path.is_file() and path.suffix == '.srt'
    content = path.read_text(encoding='utf-8')
    assert "00:01:02,000" in content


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
        assert mode in WORKERS_PY
    assert "trim_audio(src_path, media_tools.output_dir," in WORKERS_PY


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
    assert "voices=saved_podcast_voices" in WORKERS_PY
    assert "صوت\\s+مذيع\\s+البودكاست" in MAIN_PY and "صوت\\s+خبير\\s+البودكاست" in MAIN_PY


def test_main_normalize_and_merge_wiring():
    assert "elif self.mode == 'audio_normalize':" in WORKERS_PY
    assert "elif self.mode == 'audio_merge':" in WORKERS_PY
    assert r'طبّع|طبع|وازن' in MAIN_PY and r'ادمج|امسح\s+معا' in MAIN_PY
    assert "normalize_volume(src_path, media_tools.output_dir" in WORKERS_PY
    assert "concat_wav(paths_list, media_tools.output_dir)" in WORKERS_PY


def test_main_srt_auto_export_in_video_summary():
    assert "srt_path = save_srt(transcript, media_tools.output_dir, title=f'subtitles_{title}')" in WORKERS_PY
    assert "فتح ملف الترجمة SRT" in WORKERS_PY


def test_main_mic_check_command():
    assert 'افحص|فحص' in MAIN_PY and 'الميكروفون$' in MAIN_PY
    assert "sd.query_devices(default_input)" in MAIN_PY
    assert "الفعلية تحتاج اختبار تسجيل حقيقي" in MAIN_PY



def test_main_voice_stack_is_local_voice_tut_and_retired_voices_are_not_exposed():
    assert "import edge_tts" not in MAIN_PY
    assert "ar-EG-SalmaNeural" not in MAIN_PY
    assert "ar-EG-ShakirNeural" not in MAIN_PY
    assert "def choose_voicetut_model_folder()" in MAIN_PY
    assert "synthesize_voicetut(" in WORKERS_PY
    assert "persona_speech_speed(PARTIAL_FEATURES.state, self.rate)" in WORKERS_PY
    assert "sanitize_voice_state(PARTIAL_FEATURES.state)" in MAIN_PY


def test_private_mode_can_use_local_voice_tut_without_a_network_tts_gate():
    block = MAIN_PY.split("def speak_text(text, force=False):", 1)[1].split("def stop_speech_interrupt_monitor", 1)[0]
    assert "privacy_mode" not in block
    assert "voicetut_checkpoint_status()" in MAIN_PY


def test_voice_tut_is_not_a_mandatory_desktop_install_dependency():
    requirements = (ROOT / "requirements-desktop.txt").read_text(encoding="utf-8")
    assert "edge-tts" not in requirements



def test_local_audio_playback_is_not_blocked_by_private_mode():
    block = MAIN_PY.split("def play_audio(filename", 1)[1].split("def _on_audio_duration_changed", 1)[0]
    assert "privacy_mode" not in block
    assert "player.play()" in block
    align = MAIN_PY.split("def _apply_async_tts_viseme_alignment", 1)[1].split("def speak_text", 1)[0]
    assert "privacy_mode" not in align


def test_missing_voice_tut_checkpoint_keeps_normal_chat_text_only():
    block = MAIN_PY.split("def speak_text(text, force=False):", 1)[1].split("def stop_speech_interrupt_monitor", 1)[0]
    assert "pack_status = voicetut_checkpoint_status()" in block
    assert "if not pack_status['ready']:" in block
    assert block.index("return") < block.index("tts = TTSWorker")



def test_voice_and_podcast_commands_use_real_whitespace_regexes():
    assert r"r'^(?:اختار صوت|اختر صوت)\s+(.+)$'" in MAIN_PY
    assert r"r'^صوت\s+مذيع\s+البودكاست\s+(.+)$'" in MAIN_PY
    assert r"r'^صوت\s+خبير\s+البودكاست\s+(.+)$'" in MAIN_PY
    assert r"re.sub(r'\s+', ' ', clean_text)" in WORKERS_PY
    assert re.search(r"^(?:اختار صوت|اختر صوت)\s+(.+)$", "اختار صوت ياسمين").group(1) == "ياسمين"



def test_preview_voice_has_one_complete_definition_and_folder_picker_is_wired():
    assert MAIN_PY.count("def preview_luna_voice():") == 1
    assert MAIN_PY.count("def choose_voicetut_model_folder():") == 1
    assert "settings_voice_preview_button.clicked.connect(preview_luna_voice)" in MAIN_PY
    assert "settings_voicetut_model_button.clicked.connect(choose_voicetut_model_folder)" in MAIN_PY
