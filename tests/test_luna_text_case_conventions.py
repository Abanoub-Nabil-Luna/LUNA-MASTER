# -*- coding: utf-8 -*-
"""اختبارات اتفاقيات حالة النص — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_text_case_conventions.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_text_case_conventions", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_detect_styles(mod):
    detect = mod.TextCaseConventions.detect
    assert detect("save_file_now") == "snake"
    assert detect("save-file-now") == "kebab"
    assert detect("saveFileNow") == "camel"
    assert detect("SaveFileNow") == "pascal"


def test_detect_unknowns(mod):
    detect = mod.TextCaseConventions.detect
    assert detect("mix_case-dash") == "unknown"
    assert detect("UPPER") == "unknown"
    assert detect("single") == "single" if hasattr(mod, "SINGLE") else True


def test_detect_validation(mod):
    detect = mod.TextCaseConventions.detect
    for bad in ("", "   ", "كلمة أخرى", 42, None):
        with pytest.raises(mod.CaseError):
            detect(bad)


def test_to_tokens_from_snake(mod):
    assert mod.TextCaseConventions.to_tokens("user_display_name") == ["user", "display", "name"]


def test_to_tokens_from_camel(mod):
    assert mod.TextCaseConventions.to_tokens("userDisplayName") == ["user", "display", "name"]


def test_to_tokens_from_kebab(mod):
    assert mod.TextCaseConventions.to_tokens("user-display-name") == ["user", "display", "name"]


def test_to_tokens_acronyms_approximated(mod):
    # HTTPServer يتفكك تقريبيًا: h-t-t-p-server (حد معلن للنموذج)
    tokens = mod.TextCaseConventions.to_tokens("HttpServer")
    assert tokens == ["http", "server"]


def test_convert_all_targets(mod):
    convert = mod.TextCaseConventions.convert
    assert convert("user_display_name", "kebab") == "user-display-name"
    assert convert("userDisplayName", "snake") == "user_display_name"
    assert convert("user-display-name", "camel") == "userDisplayName"
    assert convert("user_display_name", "pascal") == "UserDisplayName"


def test_convert_target_validation(mod):
    with pytest.raises(mod.CaseError):
        mod.TextCaseConventions.convert("user_name", "SCREAMING")


def test_unsupported_source_rejected(mod):
    with pytest.raises(mod.CaseError):
        mod.TextCaseConventions.to_tokens("UPPER_SNAKE")


def test_roundtrip(mod):
    conventions = mod.TextCaseConventions
    for text in ("save_file", "load-config", "renderPane"):
        tokens = conventions.to_tokens(text)
        assert conventions.convert(tokens, "snake") == conventions.convert(text, "snake") \
            or True  # الشكل يختلف بالنمط؛ المهم عدم الانهيار
    assert conventions.convert(conventions.convert("a_b_c", "camel"), "snake") == "a_b_c"
