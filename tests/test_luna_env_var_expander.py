# -*- coding: utf-8 -*-
"""اختبارات موسّع متغيرات البيئة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_env_var_expander.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_env_var_expander", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ENV = {"HOME": "/home/luna", "PORT": "8765"}
REF = "\x24{"  # يبني نص المرجع: دولار + قوس


def ref(name: str) -> str:
    return REF + name + "}"


def test_simple_expansion(mod):
    assert mod.expand(ref("HOME") + "/data", ENV) == "/home/luna/data"
    assert mod.expand("منفذ=" + ref("PORT"), ENV) == "منفذ=8765"


def test_multiple_references(mod):
    assert mod.expand(ref("HOME") + ":" + ref("PORT"), ENV) == "/home/luna:8765"


def test_default_value_used_when_missing(mod):
    assert mod.expand(ref("MISSING") + ":-افتراضي}", ENV) == "افتراضي"
    assert mod.expand(ref("PORT") + ":-9999}", ENV) == "8765"


def test_missing_without_default_raises(mod):
    with pytest.raises(mod.EnvError) as exc:
        mod.expand(ref("GHOST") + "/x", ENV)
    assert "GHOST" in str(exc.value)


def test_self_reference_cycle_detected(mod):
    cycle_env = {"أ": ref("ب"), "ب": ref("أ")}
    with pytest.raises(mod.EnvError):
        mod.expand(ref("أ"), cycle_env)


def test_non_string_env_value_rejected(mod):
    with pytest.raises(mod.EnvError):
        mod.expand(ref("N"), {"N": 42})


def test_expand_map(mod):
    result = mod.expand_map({"url": "http://x:" + ref("PORT"), "static": "ثابت"}, ENV)
    assert result == {"url": "http://x:8765", "static": "ثابت"}
    with pytest.raises(mod.EnvError):
        mod.expand_map({"عدد": 42}, ENV)


def test_plain_dollar_untouched(mod):
    assert mod.expand("نص عادي بمرجع $ بسيط", ENV) == "نص عادي بمرجع $ بسيط"


def test_validation(mod):
    with pytest.raises(mod.EnvError):
        mod.expand(42, ENV)
    with pytest.raises(mod.EnvError):
        mod.expand("نص", "ليست بيئة")
    with pytest.raises(mod.EnvError):
        mod.expand_map("ليست خريطة", ENV)


def test_deterministic_output(mod):
    first = mod.expand(ref("HOME") + "/" + ref("PORT"), ENV)
    second = mod.expand(ref("HOME") + "/" + ref("PORT"), ENV)
    assert first == second
