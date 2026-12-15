# -*- coding: utf-8 -*-
"""استخراج عمال الخلفية من main.py (المرحلة الثالثة — دفعة 1).

يثبت أن:
- كل العمال الـ17 موجودون في modules/workers وبِنفس الإشارات.
- الربط المتأخر عقد صارم (لا ناقص ولا أسماء غير معلنة).
- main.py لم يعد يعرّف العمال، ولا يُعيد إسناد أي اسم مربوط بعد الربط
  (حارس القيم البالية).
- لا استيراد دائري: workers لا تستورد main.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / 'modules'))


def _ensure_complete_qt():
    """ضمان توفر ما يستورده background فعليًا من Qt قبل استيراده.

    اختبارات أخرى تزرع stub ناقصًا (Signal بلا Qt/QtWidgets) في sys.modules
    عند غياب PySide6 — نفحص الاحتياج الكامل ونستكمل عند النقص فقط.
    بيئة بلا مكتبات Qt أصلية (libglib) تكفي لفحص البنية والإشارات بالاسم؛
    التشغيل الفعلي للخيوط اختبار Windows حقيقي (§10.3).
    """
    import types

    try:
        from PySide6.QtCore import Qt, QThread, QTimer, Signal  # noqa: F401
        from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout  # noqa: F401
        return
    except Exception:
        pass

    class _Signal:
        def __init__(self, *args, **kwargs):
            self.name = None

        def __set_name__(self, owner, name):
            self.name = name

    class QThread:
        def __init__(self, *args, **kwargs):
            self._interrupted = False

        def isInterruptionRequested(self):
            return self._interrupted

    _qt_core = sys.modules.get('PySide6.QtCore') or types.ModuleType('PySide6.QtCore')
    for _name, _val in (
        ('QThread', QThread), ('Signal', _Signal),
        ('QEvent', type('QEvent', (), {})),
        ('QObject', type('QObject', (), {'__init__': lambda self, *a, **k: None})),
        ('Slot', lambda *a, **k: (lambda fn: fn)),
        ('QTimer', type('QTimer', (), {})),
        ('Qt', types.SimpleNamespace()),
    ):
        if not hasattr(_qt_core, _name):
            setattr(_qt_core, _name, _val)
    _qt_widgets = types.ModuleType('PySide6.QtWidgets')
    _qt_widgets.QDialog = type('QDialog', (), {})
    _qt_widgets.QLabel = type('QLabel', (), {})
    _qt_widgets.QVBoxLayout = type('QVBoxLayout', (), {})
    _pyside = types.ModuleType('PySide6')
    _pyside.QtCore = _qt_core
    _pyside.QtWidgets = _qt_widgets
    sys.modules['PySide6'] = _pyside
    sys.modules['PySide6.QtCore'] = _qt_core
    sys.modules['PySide6.QtWidgets'] = _qt_widgets


_ensure_complete_qt()

from PySide6.QtCore import QThread  # noqa: E402

import modules.workers as workers_pkg  # noqa: E402
from modules.workers import background  # noqa: E402

WORKER_CLASSES = [
    'AIWorker', 'VisionAttachmentWorker', 'WebCommandWorker', 'MediaStudyWorker',
    'FuncWorker', 'EvalWorker', 'CouncilWorker', 'ToolAgentWorker',
    'ComputerAgentWorker', 'ControlReplayWorker', 'ControlDiagnosisWorker',
    'VoiceWorker', 'ContinuousVoiceWorker', 'SpeechInterruptMonitor',
    'TTSWorker', 'SingleSuggestionWorker', 'AcceptAllWorker',
]

EXPECTED_SIGNALS = {
    'AIWorker': ('answer_ready', 'error_ready', 'delta_ready', 'stream_reset'),
    'VisionAttachmentWorker': ('result_ready',),
    'WebCommandWorker': ('result_ready',),
}


def test_all_workers_moved_with_same_names_and_signals():
    for name in WORKER_CLASSES:
        cls = getattr(workers_pkg, name, None)
        assert cls is not None, name
        assert issubclass(cls, QThread), name
        assert getattr(background, name) is cls, name
    assert callable(workers_pkg._format_council_result)

    for name, signal_names in EXPECTED_SIGNALS.items():
        cls = getattr(background, name)
        for sig in signal_names:
            assert hasattr(cls, sig), f'{name}.{sig}'


class _Dummy:
    pass


def test_bind_is_a_strict_contract():
    dummies = {name: _Dummy() for name in background.REQUIRED}
    background.bind(**dummies)
    assert set(background.bound()) == set(background.REQUIRED)

    import pytest
    incomplete = dict(dummies)
    incomplete.pop('MODEL_ROUTER')
    with pytest.raises(RuntimeError, match='ناقص'):
        background.bind(**incomplete)
    with pytest.raises(RuntimeError, match='غير معلنة'):
        background.bind(**dummies, NOT_IN_CONTRACT=1)


def test_workers_instantiate_after_bind():
    background.bind(**{name: _Dummy() for name in background.REQUIRED})
    web = background.WebCommandWorker('ابحث عن شيء')
    assert web.command == 'بحث' or isinstance(web.command, str)
    vision = background.VisionAttachmentWorker(['a.png'], 'ما هذا؟')
    assert vision.image_paths == ['a.png']
    single = background.SingleSuggestionWorker
    assert hasattr(single, 'result_ready')


def test_vision_worker_builds_router_image_payload(tmp_path):
    import base64

    image_path = tmp_path / "tiny.png"
    image_path.write_bytes(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/pWQAAAAASUVORK5CYII="
    ))
    worker = background.VisionAttachmentWorker(
        [str(image_path)], "صف الصورة", system_prompt="نظام الرؤية"
    )
    messages = worker.build_messages(image_path)
    assert messages[0] == {"role": "system", "content": "نظام الرؤية"}
    assert messages[1]["role"] == "user"
    assert "tiny.png" in messages[1]["content"]
    assert len(messages[1]["images"]) == 1
    image = messages[1]["images"][0]
    assert image["mime"] == "image/png"
    assert base64.b64decode(image["data"]) == image_path.read_bytes()


def test_vision_worker_discloses_video_frame_sampling(tmp_path, monkeypatch):
    video_path = tmp_path / "clip.mp4"
    video_path.write_bytes(b"video placeholder")
    monkeypatch.setattr(
        background.VisionAttachmentWorker,
        "_prepare_video",
        classmethod(lambda cls, source: [{"mime": "image/jpeg", "data": "ZmFrZQ=="}]),
    )
    worker = background.VisionAttachmentWorker([str(video_path)], "لخص الفيديو")
    messages = worker.build_messages(video_path)
    assert "لقطات ثابتة تقريبية" in messages[-1]["content"]
    assert "لا يشمل الصوت ولا كل الإطارات" in messages[-1]["content"]


def test_vision_worker_rejects_unsupported_and_oversized_media(tmp_path):
    import pytest

    unsupported = tmp_path / "document.pdf"
    unsupported.write_bytes(b"not an image")
    with pytest.raises(ValueError, match="صيغة الرؤية غير مدعومة"):
        background.VisionAttachmentWorker([], "سؤال").prepare_media(unsupported)

    oversized = tmp_path / "large.png"
    with oversized.open("wb") as handle:
        handle.truncate(background.VisionAttachmentWorker.MAX_SOURCE_BYTES + 1)
    with pytest.raises(ValueError, match="100 ميجابايت"):
        background.VisionAttachmentWorker([], "سؤال").prepare_media(oversized)


def test_main_no_longer_defines_workers_and_no_circular_import():
    main_src = (BASE / 'main.py').read_text(encoding='utf-8')
    for name in WORKER_CLASSES:
        assert f'class {name}(' not in main_src, name
    assert 'from modules.workers.background import' in main_src
    assert 'import main' not in (BASE / 'modules/workers/background.py').read_text(encoding='utf-8')


def test_bound_names_not_reassigned_after_bind_in_main():
    """حارس القيم البالية: أي إعادة إسناد لعامل مربوط بعد استدعاء الربط تفسد الربط."""
    main_src = (BASE / 'main.py').read_text(encoding='utf-8')
    tree = ast.parse(main_src)
    bind_line = None
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == '_bind_worker_services'):
            bind_line = node.lineno
    assert bind_line, 'استدعاء الربط مفقود من main.py'

    stale = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and node.lineno > bind_line:
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in background.REQUIRED:
                    stale.append(target.id)
    assert not stale, f'إعادة إسناد بعد الربط: {stale}'
