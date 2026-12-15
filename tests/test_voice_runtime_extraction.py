# -*- coding: utf-8 -*-
"""حرس دفعة D1 (State Owner الصوت): تشغيل الصوت والاستماع في modules/services/voice_runtime.py.

مثل tests/test_ui_extraction_d25.py: يثبت أن الدوال منقولة حرفيًا، أن عقد الربط
صارم، أن main.py لم يعد يعرّفها ولا يملك حالة الصوت، وأن الربط يحدث قبل app.exec().
"""
from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
MAIN = (BASE / 'main.py').read_text(encoding='utf-8')
MODULE = (BASE / 'modules' / 'services' / 'voice_runtime.py').read_text(encoding='utf-8')

MOVED = (
    'play_audio', '_on_audio_duration_changed', '_update_luna_speech_prosody',
    '_update_luna_lipsync', 'on_audio_status_changed',
    '_apply_async_tts_viseme_alignment', 'speak_text',
    'stop_speech_interrupt_monitor', 'on_speech_interrupt',
    'start_speech_interrupt_monitor', 'stop_audio',
    'sync_wake_word_action', 'stop_wake_word_listener', 'wake_word_error',
    'wake_word_detected', 'start_wake_word_listener', 'toggle_wake_word',
    'resume_continuous_voice', 'sync_continuous_voice_action',
    'stop_continuous_voice', 'start_continuous_voice', 'continuous_voice_error',
    'continuous_voice_finished', 'toggle_continuous_voice', 'voice_to_text',
    'voice_error', 'start_voice',
)

OWNED_STATE = (
    'VOICE_RATE', 'current_audio_file', 'current_viseme_timeline',
    'current_speech_prosody_timeline', 'current_tts_text', 'interrupt_monitor',
    'wake_word_worker', 'voice_worker', 'continuous_voice_worker',
    'FORCE_VOICE_ONCE',
)


def _top_level_funcs(src: str) -> set:
    tree = ast.parse(src)
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def _module_tree() -> ast.Module:
    return ast.parse(MODULE)


def test_moved_functions_live_in_module_not_main():
    main_funcs = _top_level_funcs(MAIN)
    mod_funcs = _top_level_funcs(MODULE)
    for func in MOVED:
        assert func in mod_funcs, f'{func} missing from modules/services/voice_runtime.py'
        assert func not in main_funcs, f'{func} still defined in main.py'


def test_module_owns_voice_state_and_main_does_not():
    mod_stores = set()
    for node in _module_tree().body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        mod_stores.add(x.id)
    for name in OWNED_STATE:
        assert name in mod_stores, f'{name} not initialized in voice_runtime'
    tree = ast.parse(MAIN)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        assert x.id not in OWNED_STATE, \
                            f'{x.id} must not be assigned at module level in main.py'


def test_state_fields_not_referenced_bare_in_main():
    tree = ast.parse(MAIN)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            assert node.id not in OWNED_STATE, \
                f'{node.id} still referenced in main.py (state owner moved to voice_runtime)'


def test_main_imports_accessors_and_binds_before_exec():
    for name in ('set_voice_rate', 'get_voice_rate', 'cancel_voice_worker',
                 'continuous_voice_active', 'continuous_voice_worker_ref'):
        assert name in MODULE, f'accessor {name} missing from module'
        assert name in MAIN, f'accessor {name} not imported/used in main.py'
    bind_line = MAIN.index('_bind_voice_runtime_services(')
    exec_line = MAIN.index('app.exec()')
    assert bind_line < exec_line, 'voice_runtime bind must happen before app.exec()'
    assert "set_voice_rate(str(PARTIAL_FEATURES.state.get('voice_rate', '-5%') or '-5%'))" in MAIN


def test_tts_workers_stays_shared_by_reference():
    assert 'tts_workers = []' in MAIN
    assert "'tts_workers'," in MODULE


def test_module_top_level_is_imports_defs_and_constants_only():
    tree = ast.parse(MODULE)
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef,
                             ast.ClassDef, ast.If, ast.Assign, ast.AnnAssign,
                             ast.AugAssign, ast.Try, ast.With)):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue
        raise AssertionError(
            'voice_runtime: top-level statement is neither import nor definition: '
            f'{ast.dump(node)[:120]}')


def test_verbatim_transfer_of_key_bodies():
    for token in (
        "voice_off = (not voice_reply_checkbox.isChecked()) and not FORCE_VOICE_ONCE",
        "QMediaPlayer.MediaStatus.EndOfMedia",
        "tts = TTSWorker(text, voice_selector.currentData(), VOICE_RATE)",
        "wake_word_worker = WakeWordWorker('لونا')",
        "continuous_voice_worker = ContinuousVoiceWorker()",
        "voice_worker = VoiceWorker()",
        "message_input.setPlainText(strip_wake_prefix(text))",
        "monitor.speech_detected.connect(on_speech_interrupt)",
    ):
        assert token in MODULE, f'verbatim body token missing: {token}'


def _install_dynamic_qt_stub():
    import sys
    import types
    for stale in [m for m in list(sys.modules) if m == 'PySide6' or m.startswith('PySide6.')]:
        del sys.modules[stale]

    def _dyn_attr(attr):
        if attr in ('Signal',):
            class _SignalInstance:
                def connect(self, *a, **k):
                    pass

                def emit(self, *a, **k):
                    pass

            def _signal(*a, **k):
                return _SignalInstance()
            return _signal
        if attr in ('Slot',):
            def _slot(*a, **k):
                def deco(fn):
                    return fn
                return deco
            return _slot
        if attr == 'Qt':
            return types.SimpleNamespace()
        if attr == 'QThread':
            # خيط وهمي كافٍ لعمال الخلفية: بلا هذه التواقيع تنكسر اختبارات
            # لاحقة تعيد استخدام الوحدات المستوردة تحت هذا البديل.
            class _QThread:
                def __init__(self, *a, **k):
                    self._interrupted = False

                def isInterruptionRequested(self):
                    return self._interrupted

                def requestInterruption(self):
                    self._interrupted = True
            return _QThread
        return type(attr, (), {'__init__': lambda self, *a, **k: None})

    pyside = types.ModuleType('PySide6')
    pyside.__path__ = []  # حزمة سليمة: استيراد submodule غير مصنوع يفشل ModuleNotFoundError نظيفًا
    pyside.__getattr__ = _dyn_attr
    sys.modules['PySide6'] = pyside
    for sub in ('QtCore', 'QtGui', 'QtWidgets', 'QtMultimedia'):
        mod = types.ModuleType('PySide6.' + sub)
        mod.__path__ = []
        mod.__getattr__ = _dyn_attr
        sys.modules['PySide6.' + sub] = mod
        setattr(pyside, sub, mod)


def test_bind_contract_rejects_missing_and_extra():
    import importlib
    import sys
    _install_dynamic_qt_stub()
    for stale in [m for m in list(sys.modules) if m == 'modules.services.voice_runtime']:
        del sys.modules[stale]
    module = importlib.import_module('modules.services.voice_runtime')
    required = getattr(module, 'REQUIRED')
    assert len(required) == len(set(required))

    def _fake_service(name):
        if name == 'tts_workers':
            return []
        return object()

    try:
        module.bind(**{name: _fake_service(name) for name in required})
    except Exception as error:
        raise AssertionError(f'bind with exactly REQUIRED failed: {error}')
    assert set(module.bound()) == set(required)

    for drop in required:
        services = {name: _fake_service(name) for name in required if name != drop}
        try:
            module.bind(**services)
        except TypeError:
            pass
        else:
            raise AssertionError(f'bind accepted missing service: {drop}')

    try:
        module.bind(**{name: _fake_service(name) for name in required},
                    UNEXPECTED=object())
    except TypeError:
        pass
    else:
        raise AssertionError('bind accepted an extra service')


def test_set_voice_rate_persists_like_previous_main_sites():
    import importlib
    import sys
    _install_dynamic_qt_stub()
    for stale in [m for m in list(sys.modules) if m == 'modules.services.voice_runtime']:
        del sys.modules[stale]
    module = importlib.import_module('modules.services.voice_runtime')

    calls = {}

    class _Features:
        state = {}

        @staticmethod
        def _save():
            calls['saved'] = True

    required = getattr(module, 'REQUIRED')
    services = {name: ({} if name == 'tts_workers' else object()) for name in required}
    services['PARTIAL_FEATURES'] = _Features
    module.bind(**services)
    module.set_voice_rate('+20%')
    assert module.get_voice_rate() == '+20%'
    assert _Features.state['voice_rate'] == '+20%'
    assert calls.get('saved') is True
