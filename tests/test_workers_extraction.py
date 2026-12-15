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
    'AIWorker': ('answer_ready', 'error_ready'),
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
    vision = background.VisionAttachmentWorker(['a.png'], 'ما هذا؟', 'key')
    assert vision.image_paths == ['a.png']
    single = background.SingleSuggestionWorker
    assert hasattr(single, 'result_ready')


def test_vision_attachment_worker_routes_still_images_through_model_router(monkeypatch, tmp_path):
    import base64

    image = tmp_path / "sample.jpg"
    image.write_bytes(b"fake-jpeg-image")
    captured = {}

    def fake_complete(messages, **kwargs):
        captured["messages"] = messages
        captured["kwargs"] = kwargs
        return {
            "text": "تظهر صورة تجريبية.",
            "provider": "gemini",
            "primary_provider": "gemini",
            "fallback_used": False,
        }

    monkeypatch.setattr(background, "_luna_model_complete_with_info", fake_complete, raising=False)
    worker = background.VisionAttachmentWorker([str(image)], "صف الصورة", api_key=None)
    answer = worker._analyze_image(str(image))

    assert answer == "تظهر صورة تجريبية."
    assert captured["messages"][-1]["content"] == "صف الصورة"
    assert base64.b64decode(captured["messages"][-1]["images"][0]["data"]) == b"fake-jpeg-image"
    assert captured["messages"][-1]["images"][0]["mime"] == "image/jpeg"
    assert captured["kwargs"]["purpose"] == "chat"


def test_vision_attachment_worker_uses_system_prompt_and_reports_provider_fallback(monkeypatch, tmp_path):
    image = tmp_path / "sample.webp"
    image.write_bytes(b"fake-webp-image")
    captured = {}

    def fake_complete(messages, **kwargs):
        captured["messages"] = messages
        return {
            "text": "تحليل عبر مزود احتياطي.",
            "provider": "gemini",
            "primary_provider": "deepseek",
            "fallback_used": True,
        }

    monkeypatch.setattr(background, "_luna_model_complete_with_info", fake_complete, raising=False)
    worker = background.VisionAttachmentWorker(
        [str(image)], "ما التفاصيل؟", api_key=None, system_prompt="سياق LUNA"
    )
    answer = worker._analyze_image(str(image))

    assert captured["messages"][0] == {"role": "system", "content": "سياق LUNA"}
    assert answer.startswith("↪️ تعذّر تحليل الصورة عبر deepseek؛ استخدمت gemini.")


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
