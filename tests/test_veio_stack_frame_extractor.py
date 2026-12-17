# -*- coding: utf-8 -*-
"""اختبارات مستخرج أطر التكدس — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_stack_frame_extractor.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_stack_frame_extractor", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TRACE = (
    "Traceback (most recent call last):\n"
    '  File "app/main.py", line 10, in run\n'
    "    start_engine()\n"
    '  File "app/engine.py", line 42, in start_engine\n'
    "    ignite(fuel)\n"
    "ValueError: وقود غير كافٍ"
)


def test_parse_full_trace(mod):
    report = mod.parse_traceback(TRACE)
    assert report["frame_count"] == 2
    assert report["exception_type"] == "ValueError"
    assert report["exception_message"] == "وقود غير كافٍ"
    assert report["frames"][0] == {"file": "app/main.py", "line": 10,
                                   "function": "run", "code": "start_engine()"}
    assert report["deepest"]["function"] == "start_engine"


def test_exception_without_frames(mod):
    report = mod.parse_traceback("KeyError: مفتاح غائب")
    assert report["frame_count"] == 0 and report["deepest"] is None
    assert report["exception_type"] == "KeyError"


def test_frames_without_exception(mod):
    text = '  File "a.py", line 1, in f\n    pass()'
    report = mod.parse_traceback(text)
    assert report["frame_count"] == 1 and report["exception_type"] == ""


def test_garbage_text_rejected(mod):
    for bad in ("", "   ", "سطر عادي بلا معنى"):
        with pytest.raises(mod.TraceError):
            mod.parse_traceback(bad)


def test_non_string_rejected(mod):
    with pytest.raises(mod.TraceError):
        mod.parse_traceback(123)


def test_code_line_attached_to_last_frame(mod):
    text = 'File "x.py", line 5, in outer\n    call_inner()\nFile "y.py", line 9, in inner\n    boom()'
    report = mod.parse_traceback(text)
    assert report["frames"][0]["code"] == "call_inner()"
    assert report["frames"][1]["code"] == "boom()"


def test_top_functions_deterministic(mod):
    frames = [
        mod.StackFrame("a", 1, "loop", ""),
        mod.StackFrame("b", 2, "loop", ""),
        mod.StackFrame("c", 3, "helper", ""),
    ]
    assert mod.top_functions(frames) == ["loop", "helper"]
    assert mod.top_functions(frames, limit=1) == ["loop"]


def test_top_functions_validation(mod):
    frames = [mod.StackFrame("a", 1, "f", "")]
    with pytest.raises(mod.TraceError):
        mod.top_functions(frames, limit=0)
    with pytest.raises(mod.TraceError):
        mod.top_functions(["نص"])


def test_negative_line_parsed_as_is(mod):
    # أرقام الأسطر من السجل دائمًا موجبة؛ المدخل السالب يُقبل كما ورد (لا تخمين)
    text = 'File "x.py", line 0, in f'
    report = mod.parse_traceback(text)
    assert report["frames"][0]["line"] == 0


def test_frame_dict_shape(mod):
    frame = mod.StackFrame("a.py", 3, "fn", "code()")
    assert set(frame.to_dict()) == {"file", "line", "function", "code"}
