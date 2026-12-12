"""Phase 6 batch 1 — بودكاست حواري بصوتين + ملفات الأصوات المحفوظة."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

for _p in (str(Path(__file__).resolve().parent.parent / "modules" / "study"),
           str(Path(__file__).resolve().parent.parent / "modules" / "core"),
           str(Path(__file__).resolve().parent.parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import lok_podcast_studio as podcast
from lok_podcast_studio import (PodcastStudioError, build_podcast_script, describe_podcast,
                                parse_script, script_text, synthesize_podcast)

MAIN_PY = (Path(__file__).resolve().parent.parent / "main.py").read_text(encoding="utf-8")
WORKERS_PY = (Path(__file__).resolve().parent.parent / "modules" / "workers" / "background.py").read_text(encoding="utf-8")


SAMPLE = ("مرحبًا بكم في محاضرة علم النفس.\n\n"
          "الذاكرة قصيرة المدى تحتفظ بسبعة عناصر تقريبًا لمدة عشرين ثانية. "
          "التكرار المتباعد ينقل المعلومة إلى الذاكرة طويلة المدى.\n\n"
          "النوم الكافي بعد المذاكرة يحسّن التثبيت بنسبة ملحوظة.")


def _fake_llm_script():
    return ("المذيع: مرحبًا، اليوم نتحدث عن الذاكرة.\n"
            "الخبير: الذاكرة قصيرة المدى تحتفظ بسبعة عناصر تقريبًا.\n"
            "المذيع: وكيف نثبّت المعلومة؟\n"
            "الخبير: التكرار المتباعد ينقل المعلومة إلى الذاكرة طويلة المدى.\n"
            "المذيع: شكرًا لكم.")


# ---------- parse_script ----------

def test_parse_script_accepts_host_and_expert_lines():
    turns = parse_script(_fake_llm_script())
    assert [t["role"] for t in turns] == ["host", "expert", "host", "expert", "host"]
    assert turns[1]["text"].startswith("الذاكرة")


def test_parse_script_tolerates_arabic_colon_and_spaces():
    turns = parse_script("الخبير ：  نص تجريبي\nالمذيع: سؤال\n")
    assert len(turns) == 2 and turns[0]["role"] == "expert"


def test_parse_script_rejects_script_without_valid_turns():
    with pytest.raises(PodcastStudioError):
        parse_script("نص عشوائي بلا أدوار حوار\nسطر آخر")


# ---------- build_podcast_script ----------

def test_build_podcast_script_uses_llm_when_parseable():
    pack = build_podcast_script("علم النفس", SAMPLE, llm=lambda prompt: _fake_llm_script())
    assert pack["mode"] == "llm"
    assert len(pack["turns"]) == 5


def test_build_podcast_script_falls_back_offline_on_bad_llm_output():
    pack = build_podcast_script("علم النفس", SAMPLE, llm=lambda prompt: "رد غير حواري من النموذج")
    assert pack["mode"] == "offline"
    roles = [t["role"] for t in pack["turns"]]
    assert roles[0] == "host" and roles.count("expert") >= 2


def test_build_podcast_script_offline_turns_carry_source_content():
    pack = build_podcast_script("علم النفس", SAMPLE)
    expert_text = " ".join(t["text"] for t in pack["turns"] if t["role"] == "expert")
    assert "التكرار المتباعد" in expert_text
    assert "النوم الكافي" in expert_text


def test_build_podcast_script_rejects_short_source():
    with pytest.raises(PodcastStudioError):
        build_podcast_script("قصير", "نص قصير جدًا")


def test_script_text_format():
    pack = build_podcast_script("مادة", SAMPLE)
    text = script_text(pack)
    assert "المذيع:" in text and "الخبير:" in text


# ---------- synthesize_podcast ----------

def test_synthesize_podcast_with_fake_tts_without_ffmpeg(tmp_path, monkeypatch):
    monkeypatch.setattr(podcast, "_ffmpeg_path", lambda: None)
    written = []

    def fake_tts(text, voice, rate, target):
        written.append((text, voice, rate))
        target.write_bytes(b"ID3fakeaudio")

    pack = build_podcast_script("علم النفس", SAMPLE)
    result = synthesize_podcast(pack["turns"], tmp_path, title="علم النفس", tts=fake_tts)
    assert result["stitched"] is False and result["audio"] is None
    assert len(result["segments"]) == len(pack["turns"])
    assert all(seg.is_file() and seg.stat().st_size > 0 for seg in result["segments"])
    assert len(written) == len(pack["turns"])
    voices_used = {v for _, v, _ in written}
    assert voices_used <= set(podcast.DEFAULT_VOICES.values())


def test_synthesize_podcast_stitches_with_ffmpeg(tmp_path, monkeypatch):
    def fake_run(*args, **kwargs):
        cmd = args[0] if args else kwargs.get("cmd", [])
        Path(cmd[-1]).write_bytes(b"merged")
        return type("P", (), {"returncode": 0})()

    monkeypatch.setattr(podcast, "_ffmpeg_path", lambda: "/usr/bin/ffmpeg")
    monkeypatch.setattr(podcast.subprocess, "run", fake_run)

    def fake_tts(text, voice, rate, seg):
        seg.write_bytes(b"seg")

    pack = build_podcast_script("مادة", SAMPLE)
    result = synthesize_podcast(pack["turns"], tmp_path, title="مادة", tts=fake_tts)
    assert result["stitched"] is True
    assert result["audio"] is not None


def test_synthesize_podcast_removes_segments_when_tts_fails(tmp_path):
    def bad_tts(text, voice, rate, target):
        raise RuntimeError("no network")

    with pytest.raises(PodcastStudioError):
        synthesize_podcast([{"role": "host", "text": "نص طويل بما يكفي هنا"}], tmp_path, tts=bad_tts)
    assert not list(tmp_path.glob("podcast_*.wav"))


def test_synthesize_podcast_rejects_empty_turns(tmp_path):
    with pytest.raises(PodcastStudioError):
        synthesize_podcast([], tmp_path, tts=lambda *a: None)


def test_synthesize_podcast_custom_voices(tmp_path):
    used = {}

    def fake_tts(text, voice, rate, target):
        used.setdefault(voice, 0)
        used[voice] += 1
        target.write_bytes(b"x")

    synthesize_podcast([{"role": "host", "text": "أ"}, {"role": "expert", "text": "ب"}],
                       tmp_path, voices={"host": "Ahmed", "expert": "Yasmin"},
                       tts=fake_tts)
    assert set(used) == {"Ahmed", "Yasmin"}


# ---------- describe ----------

def test_describe_podcast_reports_unstitched_honestly():
    pack = {"title": "مادة", "mode": "offline", "turns": [{"role": "host", "text": "أ"}]}
    audio = {"title": "مادة", "turns": 3, "stitched": False, "segments": [Path("a.wav")] * 3}
    text = describe_podcast(pack, audio)
    assert "ffmpeg" in text and "منفصلة" in text and "دون نموذج" in text


# ---------- main.py wiring guards ----------

def test_main_imports_podcast_studio():
    assert "from lok_podcast_studio import (build_podcast_script, synthesize_podcast, describe_podcast," in MAIN_PY
    assert "script_text, PODCAST_SYSTEM_PROMPT" in MAIN_PY


def test_main_podcast_mode_branch():
    assert "elif self.mode == 'podcast':" in WORKERS_PY
    assert "study_suite.summarize(source['id']" in WORKERS_PY
    assert "synthesize_podcast(pack['turns'], media_tools.output_dir, title=source['name']" in WORKERS_PY
    assert "describe_podcast(pack, audio_pack)" in WORKERS_PY


def test_main_podcast_chat_command():
    assert "بودكاست(?:\\s+دراسي)?(?:\\s+من\\s+(?:المادة|الدرس|الملف))?|podcast" in MAIN_PY
    assert "_launch_media_study('podcast', study_payload)" in MAIN_PY


def test_main_voice_profile_commands():
    assert "احفظ|سمِّ|سمّ" in MAIN_PY and "الصوت\\s+الحالي\\s+باسم" in MAIN_PY
    assert "بدّل|بدل|استخدم|استعمل" in MAIN_PY and "الصوت\\s+إلى" in MAIN_PY
    assert "الأصوات\\s+المحفوظة" in MAIN_PY
    assert "voice_profiles" in MAIN_PY
    assert "PARTIAL_FEATURES._save()" in MAIN_PY


def test_main_podcast_llm_uses_podcast_purpose():
    assert "purpose='podcast'" in WORKERS_PY
    assert "PODCAST_SYSTEM_PROMPT" in MAIN_PY
