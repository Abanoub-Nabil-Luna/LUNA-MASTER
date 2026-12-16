# -*- coding: utf-8 -*-
"""اختبارات استوديو الفيديو (النظام 9) — تخطيط ورسائل إرشادية بلا أدوات خارجية."""
from pathlib import Path

import pytest

import lok_video_studio as vs
from lok_video_studio import (
    VideoStudioError,
    analyze_clip,
    describe_conversion_plan,
    describe_video_result,
    execute_conversion,
    execute_frame_extraction,
    plan_conversion,
    plan_frame_extraction,
    route_target,
)


def test_route_target():
    assert route_target('mp3') == 'ffmpeg'
    assert route_target('.WebM') == 'ffmpeg'
    assert route_target('pdf') == 'libreoffice'
    with pytest.raises(VideoStudioError):
        route_target('xyz')


def test_plan_ffmpeg_missing_audio_target():
    plan = plan_conversion('clip.mp4', 'mp3', which=lambda name: None)
    assert plan['tool'] == 'ffmpeg' and plan['available'] is False
    assert 'winget' in plan['guidance_ar']
    assert 'ffmpeg -version' in plan['guidance_ar']
    assert '-vn' in plan['command']
    assert plan['command'][0] == 'ffmpeg'


def test_plan_ffmpeg_video_target_with_tool(tmp_path):
    src = tmp_path / 'clip.mov'
    src.write_bytes(b'\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2')
    def fake_which(name):
        return f'C:/tools/{name}.exe'
    plan = plan_conversion(src, 'webm', which=fake_which)
    assert plan['available'] is True and plan['guidance_ar'] == ''
    assert plan['command'][0] == 'C:/tools/ffmpeg.exe'
    assert '-vn' not in plan['command']
    assert plan['target_path'].endswith('clip.webm')


def test_plan_libreoffice_missing():
    plan = plan_conversion('report.docx', 'pdf', which=lambda name: None)
    assert plan['tool'] == 'libreoffice'
    assert plan['available'] is False
    assert 'LibreOffice' in plan['guidance_ar'] and 'soffice' in plan['command'][0]


def test_execute_conversion_missing_raises():
    plan = plan_conversion('clip.mp4', 'mp3', which=lambda name: None)
    with pytest.raises(VideoStudioError) as err:
        execute_conversion(plan, runner=lambda cmd: None)
    assert 'winget' in str(err.value)


def test_execute_conversion_with_fake_runner(tmp_path):
    src = tmp_path / 'clip.mp4'
    src.write_bytes(b'\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2')
    plan = plan_conversion(src, 'mp3', which=lambda name: str(tmp_path / 'ffmpeg.exe'))
    Path(plan["target_path"]).write_bytes(b"ID3")  # الأداة المزيفة «أنشأت» الهدف
    calls = []
    def runner(cmd):
        calls.append(list(cmd))
        return type('Proc', (), {'returncode': 0})()
    result = execute_conversion(plan, runner=runner)
    assert result['ok'] is True and result['target_path'] == plan['target_path']
    assert calls and calls[0][0] == str(tmp_path / "ffmpeg.exe")


def test_execute_conversion_failure(tmp_path):
    plan = plan_conversion('clip.mp4', 'mp3', which=lambda name: 'ff')
    def runner(cmd):
        return type('Proc', (), {'returncode': 1, 'stderr': b'boom at stream'})()
    with pytest.raises(VideoStudioError) as err:
        execute_conversion(plan, runner=runner)
    assert 'boom at stream' in str(err.value)


def test_frame_plan_missing_and_invalid_dropped():
    plan = plan_frame_extraction('clip.mp4', [1.0, 'bad', -3, 5.25], which=lambda name: None)
    assert plan['planned_frames'] == 2 and plan['available'] is False
    assert 'winget' in plan['guidance_ar']


def test_frame_plan_available(tmp_path):
    plan = plan_frame_extraction(tmp_path / 'clip.mp4', [1.0, 5.25], out_dir=tmp_path / 'frames',
                                 which=lambda name: 'ffexe')
    assert plan['planned_frames'] == 2
    first = plan["commands"][0]
    assert '-frames:v' in first and '1' in first
    assert first[0] == 'ffexe'


def test_execute_frame_extraction_with_fake_runner(tmp_path):
    plan = plan_frame_extraction(tmp_path / 'clip.mp4', [1.0, 2.0], out_dir=tmp_path,
                                 which=lambda name: 'ffexe')
    def runner(cmd):
        Path(cmd[-1]).write_bytes(b"png")
        return type('Proc', (), {'returncode': 0})()
    result = execute_frame_extraction(plan, runner=runner)
    assert result['ok'] is True and result['extracted'] == 2


def test_frame_plan_no_valid_stamps_raises():
    with pytest.raises(VideoStudioError):
        plan_frame_extraction('clip.mp4', ['bad', None], which=lambda name: None)


def test_describe_video_result():
    fake = {'format': 'mp4-container', 'duration_seconds': 12.5, 'width': 1920, 'height': 1080,
            'codecs': [{'fourcc': 'avc1', 'label': 'H.264'}], 'brands': ['isom'],
            'note': 'تحليل حاوية فقط.'}
    text = describe_video_result(fake)
    assert '1920×1080' in text and 'H.264' in text and '12.5' in text and 'isom' in text


def test_describe_conversion_plan_unavailable():
    plan = plan_conversion('clip.mp4', 'mkv', which=lambda name: None)
    text = describe_conversion_plan(plan)
    assert 'winget' in text and 'ffmpeg' in text


def test_analyze_clip_adds_summary(monkeypatch, tmp_path):
    monkeypatch.setattr(vs, 'analyze_video_file',
                        lambda path: {'format': 'mp4-container', 'duration_seconds': 3.0,
                                      'width': 640, 'height': 360, 'codecs': [], 'brands': [],
                                      'analysis': 'container_only', 'note': ''})
    result = analyze_clip(tmp_path / 'clip.mp4')
    assert result['summary_ar'] and '640×360' in result['summary_ar']


def test_media_tools_wiring():
    src = (Path(__file__).resolve().parents[1] / "modules" / "study" / "loky_media_study_tools.py").read_text(encoding="utf-8")
    assert 'from lok_video_studio import analyze_clip' in src
    assert 'return analyze_clip(path)' in src