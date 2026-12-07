from __future__ import annotations

import asyncio
import importlib.machinery
import os
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

import loky_browser_use as bu_module  # noqa: E402
from loky_browser_use import (  # noqa: E402
    BrowserUseTaskError,
    LUNABrowserUseEngine,
    TOOL_DESCRIPTIONS,
    engine_selected,
    is_available,
    seed_domains,
)


class FakeResult:
    def __init__(self, text: str):
        self._text = text

    def final_result(self) -> str:
        return self._text


@pytest.fixture
def fake_browser_use(monkeypatch):
    """Replace browser_use with a deterministic in-memory fake (no browser, no network)."""
    created: dict = {}

    class FakeAgent:
        def __init__(self, task, llm=None, *, browser=None, **kwargs):
            created["agent_task"] = task
            created["agent_llm"] = llm
            created["agent_browser"] = browser
            created["agent_kwargs"] = kwargs

        async def run(self, max_steps=100, timeout=1700, **kwargs):
            created["run_kwargs"] = {"max_steps": max_steps, "timeout": timeout}
            return FakeResult(created.get("result_text", "ناتج المهمة"))

    class FakeBrowser:
        def __init__(self, kind=None, **kwargs):
            created["browser_kind"] = kind
            created["browser_kwargs"] = kwargs

    class FakeChatOpenAI:
        def __init__(self, model, *, base_url=None, api_key=None, **kwargs):
            created["llm"] = {"model": model, "base_url": base_url, "api_key": api_key}

    fake_llm = types.ModuleType("browser_use.llm")
    fake_llm.ChatOpenAI = FakeChatOpenAI
    fake_mod = types.ModuleType("browser_use")
    fake_mod.Agent = FakeAgent
    fake_mod.Browser = FakeBrowser
    fake_mod.llm = fake_llm
    fake_mod.__spec__ = importlib.machinery.ModuleSpec("browser_use", None)
    monkeypatch.setitem(sys.modules, "browser_use", fake_mod)
    monkeypatch.setitem(sys.modules, "browser_use.llm", fake_llm)
    return created


def _engine(env=None, authorize=None, profile_dir=None):
    return LUNABrowserUseEngine(authorize=authorize, profile_dir=profile_dir, env=env)


# --------------------------------------------------------------------------- opt-in

def test_engine_off_by_default():
    assert engine_selected({}) is False
    assert engine_selected({"LUNA_BROWSER_ENGINE": ""}) is False
    assert engine_selected({"LUNA_BROWSER_ENGINE": "playwright"}) is False


def test_engine_selected_only_with_explicit_opt_in():
    assert engine_selected({"LUNA_BROWSER_ENGINE": "browser_use"}) is True
    assert engine_selected({"LUNA_BROWSER_ENGINE": " Browser_Use "}) is True


def test_is_available_runs_without_side_effects():
    ok, reason = is_available()
    assert isinstance(ok, bool)
    if not ok:
        assert reason  # a missing package must name its reason


# --------------------------------------------------------------------------- domains

def test_seed_domains_from_seed_urls_and_extra():
    domains = seed_domains(
        ["https://Example.com/page?token=x", "https://example.org/"],
        "Extra.COM, ,, bad host",
    )
    assert domains == ["example.com", "example.org", "extra.com"]


def test_seed_domains_rejects_private_and_invalid_urls():
    with pytest.raises(BrowserUseTaskError):
        seed_domains(["http://localhost:8080/admin"])
    with pytest.raises(BrowserUseTaskError):
        seed_domains(["http://192.168.1.5/"])
    with pytest.raises(BrowserUseTaskError):
        seed_domains(["ftp://example.com/file"])


def test_seed_domains_empty_when_nothing_given():
    assert seed_domains([], "") == []


# --------------------------------------------------------------------------- fail-closed

def test_run_task_requires_domains_before_anything():
    calls = []
    engine = _engine(env={}, authorize=lambda name, desc: calls.append((name, desc)))
    with pytest.raises(BrowserUseTaskError):
        engine.run_task("ابحث عن أسعار الشاشات")
    assert calls == []  # refused before consuming any approval


def test_run_task_requires_explicit_llm_fail_closed(fake_browser_use):
    calls = []
    engine = _engine(env={}, authorize=lambda name, desc: calls.append((name, desc)))
    with pytest.raises(BrowserUseTaskError):
        engine.run_task("مهمة", ["https://example.com/"])
    # Authorization is attempted at effect time (one-use grant consumed), then the
    # missing LLM config stops the run before any browser or network is touched.
    assert len(calls) == 1
    assert calls[0][0] == "browser_use_run_task"
    assert "example.com" in calls[0][1]


def test_task_length_limits(fake_browser_use):
    engine = _engine(
        env={"LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1"},
        authorize=lambda *_: None,
    )
    with pytest.raises(BrowserUseTaskError):
        engine.run_task("", ["https://example.com/"])
    with pytest.raises(BrowserUseTaskError):
        engine.run_task("x" * 4001, ["https://example.com/"])


# --------------------------------------------------------------------------- happy path

def test_run_task_uses_local_private_browser_with_domain_bounds(fake_browser_use, tmp_path, monkeypatch):
    env = {
        "LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1",
        "LUNA_BROWSER_USE_LLM_MODEL": "llama3.1",
        "LUNA_BROWSER_USE_LLM_API_KEY": "ollama",
    }
    engine = _engine(env=dict(env), authorize=lambda *_: None, profile_dir=tmp_path / "prof")

    monkeypatch.setenv("ANONYMIZED_TELEMETRY", "true")  # must be forced back off
    result = engine.run_task("ابحث عن X", ["https://example.com/a"])
    assert result == "ناتج المهمة"
    assert fake_browser_use["llm"] == {
        "model": "llama3.1",
        "base_url": "http://127.0.0.1:11434/v1",
        "api_key": "ollama",
    }
    assert fake_browser_use["browser_kind"] == "chromium"
    bkw = fake_browser_use["browser_kwargs"]
    assert str(bkw["user_data_dir"]) == str(tmp_path / "prof")
    assert bkw["allowed_domains"] == ["example.com"]
    assert bkw["block_ip_addresses"] is True
    akw = fake_browser_use["agent_kwargs"]
    assert akw["web_search"] is False
    assert akw["judge"] is False
    assert fake_browser_use["run_kwargs"] == {"max_steps": 24, "timeout": 180.0}
    assert os.environ["ANONYMIZED_TELEMETRY"] == "false"
    assert os.environ["BROWSER_USE_SETUP_LOGGING"] == "false"


def test_judge_is_opt_in_only(fake_browser_use):
    created = fake_browser_use
    engine = _engine(
        env={
            "LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1",
            "LUNA_BROWSER_USE_JUDGE": "1",
        },
        authorize=lambda *_: None,
    )
    engine.run_task("مهمة", ["https://example.com/"])
    assert created["agent_kwargs"]["judge"] is True


def test_extra_domains_env_extends_allowlist(fake_browser_use):
    created = fake_browser_use
    engine = _engine(
        env={
            "LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1",
            "LUNA_BROWSER_USE_EXTRA_DOMAINS": "cdn.example.net",
        },
        authorize=lambda *_: None,
    )
    engine.run_task("مهمة", ["https://example.com/"])
    assert created["browser_kwargs"]["allowed_domains"] == ["example.com", "cdn.example.net"]


# --------------------------------------------------------------------------- output

def test_result_urls_are_sanitized(fake_browser_use):
    fake_browser_use["result_text"] = (
        "شوف https://example.com/p?access_token=SECRET#frag وخلصنا https://sub.example.org/x?y=1"
    )
    engine = _engine(
        env={"LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1"},
        authorize=lambda *_: None,
    )
    result = engine.run_task("مهمة", ["https://example.com/"])
    assert "https://example.com/p" in result
    assert "access_token" not in result
    assert "SECRET" not in result
    assert "frag" not in result
    assert "https://sub.example.org/x" in result
    assert "?y=1" not in result


def test_result_is_truncated(fake_browser_use):
    fake_browser_use["result_text"] = "x" * 5000
    engine = _engine(
        env={"LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1"},
        authorize=lambda *_: None,
    )
    result = engine.run_task("مهمة", ["https://example.com/"])
    assert result.endswith("[تم اقتطاع الناتج]")
    assert len(result) < 5000


def test_empty_final_result_falls_back_safely(fake_browser_use):
    fake_browser_use["result_text"] = ""
    engine = _engine(
        env={"LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1"},
        authorize=lambda *_: None,
    )
    result = engine.run_task("مهمة", ["https://example.com/"])
    assert "بدون ناتج نصي" in result


# --------------------------------------------------------------------------- tool specs

def test_tool_specs_shape_matches_tool_agent_contract(fake_browser_use):
    engine = _engine(
        env={"LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1"},
        authorize=lambda *_: None,
    )
    specs = engine.tool_specs()
    assert len(specs) == 1
    spec = specs[0]
    assert spec["name"] == "browser_use_run_task"
    assert spec["description"] == TOOL_DESCRIPTIONS["browser_use_run_task"]
    assert spec["permission"] == "browser"
    assert spec["risk"] == "costly"
    assert spec["always_confirm"] is True
    assert set(spec["params"]) == {"task", "url"}
    assert callable(spec["fn"])
    out = spec["fn"]({"task": "مهمة", "url": "https://example.com/"})
    assert out == "ناتج المهمة"


def test_tool_fn_returns_safe_message_on_error():
    engine = _engine(env={}, authorize=lambda *_: None)  # no LLM config → refused
    specs = engine.tool_specs()
    out = specs[0]["fn"]({"task": "مهمة", "url": "https://example.com/"})
    assert out.startswith("تعذر تنفيذ المتصفح")


# --------------------------------------------------------------------------- concurrency

def test_run_task_works_inside_a_running_event_loop(fake_browser_use):
    engine = _engine(
        env={"LUNA_BROWSER_USE_LLM_BASE_URL": "http://127.0.0.1:11434/v1"},
        authorize=lambda *_: None,
    )

    async def main():
        return engine.run_task("مهمة", ["https://example.com/"])

    assert asyncio.run(main()) == "ناتج المهمة"
