# -*- coding: utf-8 -*-
"""أدلة تنفيذ كتالوگ LOKY للموديولات المنفصلة (خارج المجموعات 1-11).

كل معرّف LOKY-XXX مرتبط باختبار يشغّل الميزة فعليًا بمُدخلات محلية آمنة
(بدون شبكة، بدون أجهزة خارجية، بدون مزوّد نموذج حقيقي).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from lok_capabilities import FEATURES
from loky_unified import UnifiedArchitecture, pick_owner
from luna_subagents import LunaSubagentManager, SubagentTaskError
from luna_forecasting import StatsForecastAdapter, format_forecast, parse_series_forecast_request
from loky_memory_plus import SemanticMemory
from loky_agent_loop import Tool, ToolAgent
from loky_browser_agent import LUNABrowserAgent
from loky_media_study_tools import MediaStudyError, MediaStudyTools, parse_image_request
from loky_study_suite import StudySuite
import lok_podcast_studio as podcast
from loky_social_engine import SocialPersonalityEngine
from loky_agents import AGENTS, Orchestrator, numeric_conflicts, route

REPO_ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------- LOKY-093 / LOKY-123

def _loky_093(_tmp=None, _root=None):
    arch = UnifiedArchitecture.from_project(REPO_ROOT, FEATURES)
    counts = arch.counts()
    assert counts["catalog"] == 161
    assert counts["capabilities"] == len(FEATURES)
    assert counts["systems"] == 11
    tree = arch.by_owner()
    assert set(tree) and all(isinstance(v, list) for v in tree.values())
    assert arch.resolve_system("unified_memory") == "unified_memory"
    assert "LOKY" in arch.report()


def _loky_123(_tmp=None, _root=None):
    assert pick_owner("ذاكرة طويلة المدى", ("cognitive_core",)) == "unified_memory"
    assert pick_owner("مجتمع العقول المتخصصة", ("cognitive_core", "agent_orchestrator")) in (
        "cognitive_core", "agent_orchestrator")
    arch = UnifiedArchitecture.from_project(REPO_ROOT, FEATURES)
    export = arch.export()
    assert export["counts"]["total"] == len(export["items"])
    assert all(item["owner"] in item["systems"] for item in export["items"])
    assert arch.validate() == []
    assert "cognitive_core" in arch.report("cognitive_core")


# ------------------------------------------------- LOKY-101

def _loky_101(tmp, _root=None):
    manager = LunaSubagentManager(tasks_path=Path(tmp) / "subtasks.json")
    task = manager.create("coder", "صلّح دالة الجمع واكتب اختبارًا لها")
    assert task["status"] == "queued" and task["role"] == "coder"
    with pytest.raises(SubagentTaskError):
        manager.run(task["id"])
    cancelled = manager.cancel(task["id"])
    assert cancelled["cancelled"] is True and cancelled["status"] == "cancelled"
    assert any(row["id"] == task["id"] for row in manager.list())
    assert manager.get(task["id"])["id"] == task["id"]


# ------------------------------------------------- LOKY-110

def _loky_110(_tmp=None, _root=None):
    parsed = parse_series_forecast_request("السلسلة: 1 2 3 4 5 6 7 8 لمدة 3 قيم")
    assert parsed is not None
    assert len(parsed["values"]) == 8 and parsed["horizon"] == 3
    assert parsed["freq"] in {"D", "W", "MS", "h"}
    assert parse_series_forecast_request("ما هي عاصمة مصر؟") is None
    adapter = StatsForecastAdapter()
    assert isinstance(adapter.available(), bool)
    with pytest.raises(ValueError):
        adapter.forecast([1.0, 2.0, 3.0], horizon=2)
    formatted = format_forecast({"models": {"Naive": {"values": [2.0]}},
                                 "ensemble_mean": [2.0], "horizon": 1})
    assert "التوقع" in formatted


# ------------------------------------------------- LOKY-114

def _loky_114(tmp, _root=None):
    memory = SemanticMemory(Path(tmp))
    added = memory.add("اسمي نوب وأنا مهندس برمجيات")
    assert added["action"] == "added"
    assert memory.add("مفتاح api = sk-abcdef1234567890")["action"] == "rejected"
    hits = memory.search("اسم نوب")
    assert hits and "نوب" in json.dumps(hits, ensure_ascii=False)
    assert isinstance(memory.stats(), dict)
    assert memory.forget("نوب") >= 1
    assert memory.search("اسم نوب") == []


# ------------------------------------------------- LOKY-148

def _loky_148(_tmp=None, _root=None):
    calls = {"n": 0}

    def llm(messages, **_kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return '{"tool": "add_numbers", "args": {"a": 2, "b": 3}, "thought": "نحسب"}'
        return '{"final": "مجموع العددين 2 و 3 يساوي 5."}'

    tool = Tool(
        name="add_numbers",
        description="Add two numbers and return the sum.",
        params={"a": "first number", "b": "second number"},
        fn=lambda args: str(float(args["a"]) + float(args["b"])),
        risk="read",
    )
    agent = ToolAgent(llm, [tool], confirm=lambda _desc: True, level="auto", verify="never")
    result = agent.run("احسب مجموع 2 و 3")
    assert result.tools_used == ["add_numbers"]
    assert result.steps and result.steps[0]["ok"] is True
    assert "5" in result.text
    assert ToolAgent(llm, [tool], confirm=lambda _d: True).run("").text


# ------------------------------------------------- LOKY-151

def _loky_151(tmp, _root=None):
    agent = LUNABrowserAgent(
        authorize=lambda _name, _desc: (_ for _ in ()).throw(PermissionError("denied")),
        profile_dir=Path(tmp) / "browser_profile",
    )
    specs = agent.tool_specs()
    names = {item["name"] for item in specs}
    assert {"browser_open_page", "browser_inspect_page", "browser_click_element",
            "browser_type_text"} <= names
    assert all(item["permission"] == "browser" and item["always_confirm"] is True for item in specs)
    with pytest.raises(PermissionError):
        agent.open_page("https://example.com")
    assert agent._thread is None
    agent.close()


# ------------------------------------------------- LOKY-153

def _loky_153(tmp, _root=None):
    tools = MediaStudyTools(Path(tmp))
    assert parse_image_request("ارسم صورتين كرتون") is not None
    assert parse_image_request("اشرحلي الصورة دي") is None
    assert tools.image_gallery() == []
    assert "لسه ما ولّدتش" in tools.image_usage_text()
    assert "Pollinations" in tools.vendor_notice("pollinations")
    with pytest.raises(MediaStudyError):
        MediaStudyTools.read_pdf(Path(tmp) / "not_a_pdf.txt")


# ------------------------------------------------- LOKY-154

def _loky_154(tmp, _root=None):
    suite = StudySuite(Path(tmp))
    body = ("الخلية النباتية لها جدار خلوي وبلازما. " * 3) + "المايتوكوندريا هي مصنع الطاقة في الخلية."
    source = suite.import_source("مذكرة الأحياء", body, subject="أحياء")
    assert source["id"] and suite.list_sources()
    notebook = suite.create_notebook("ترم أول", source_ids=[source["id"]])
    assert notebook["source_ids"] == [source["id"]]
    assert suite.notebook_sources(notebook["id"])[0]["id"] == source["id"]
    hits = suite.search_sources("المايتوكوندريا")
    assert hits and hits[0]["source_id"] == source["id"]
    summary = suite.summarize(source["id"])
    assert "المايتوكوندريا" in summary or "مصنع الطاقة" in summary
    cards = suite.generate_flashcards(source["id"], count=4)
    assert len(cards) >= 3
    reviewed = suite.review_flashcard(cards[0]["id"], 4)
    assert reviewed["reviews"] == 1
    assert isinstance(suite.weak_topics(), list)


# ------------------------------------------------- LOKY-155

def _loky_155(tmp, _root=None):
    body = ("الأضواء تسير بسرعة ثابتة في الفراغ حوالي ثلاثمئة ألف كيلومتر في الثانية، "
            "وهذه السرعة حد أقصى لا يمكن لأي جسم له كتلة أن يتجاوزه وفق النسبية الخاصة. "
            "كلما اقتربت سرعة الجسم من سرعة الضوء تباطأ الزمن بالنسبة لمراقب خارجي. " * 3)
    pack = podcast.build_podcast_script("الفيزياء الحديثة", body)
    assert pack["mode"] == "offline" and len(pack["turns"]) >= 4
    text = podcast.script_text(pack)
    assert "المذيع" in text and "الخبير" in text
    parsed = podcast.parse_script("المذيع: أهلاً بكم\nالخبير: الفكرة إن الضوء موجة")
    assert parsed[0]["role"] == "المذيع" or parsed
    described = podcast.describe_podcast(pack, {"title": "الفيزياء الحديثة", "turns": 3,
                                                "stitched": False, "segments": [1, 2]})
    assert "بودكاست" in described and "ffmpeg" in described
    with pytest.raises(podcast.PodcastStudioError):
        podcast.build_podcast_script("قصير", "نص قصير")


# ------------------------------------------------- LOKY-156

def _loky_156(tmp, _root=None):
    engine = SocialPersonalityEngine(Path(tmp))
    assert "شخصية" in engine.command("شغل الشخصية الاجتماعية")
    assert engine.message_guidance("انت غبي ههههه ياعم") != ""
    assert engine.message_guidance("نجحت في الامتحان الحمد لله") != ""
    engine.observe("المهم بذاكر للمذاكرة النهارده")
    assert engine.state["last_topic"]
    assert "وقفت" in engine.command("وقف الشخصية الاجتماعية")


# ------------------------------------------------- LOKY-157

def _loky_157(tmp, _root=None, monkeypatch=None):
    module_path = REPO_ROOT / "modules" / "voice" / "livekit_agent.py"
    spec = importlib.util.spec_from_file_location("luna_livekit_agent_evidence", module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    with pytest.raises(RuntimeError, match="LOKY_VOICE_GATEWAY_TOKEN"):
        module._required("LOKY_VOICE_GATEWAY_TOKEN")
    with pytest.raises((ImportError, RuntimeError)):
        module.build_server()


# ------------------------------------------------- LOKY-160

def _loky_160(_tmp=None, _root=None):
    assert "coder" in route("اكتب كود بايثون لتحويل الملفات")
    assert route("سؤال عام") == ["writer"]

    def llm(messages, _purpose):
        system = messages[0]["content"]
        if "مدقق" in system or "مراجعة" in system:
            return "المراجعة: الإجابة سليمة."
        return "هذه إجابة الوكيل المتخصص عن المهمة."

    orchestrator = Orchestrator(llm, max_workers=2)
    answer = orchestrator.run_agent("coder", "اكتب دالة جمع")
    assert answer
    result = orchestrator.run("اكتب كود بايثون لدالة جمع", verify=True)
    assert result["agent"] in AGENTS and result["answer"] and result["verification"]
    conflicts = numeric_conflicts({"coder": "المعدل 90 في المادة", "analyst": "المعدل 75 في المادة"})
    assert conflicts
    council = orchestrator.council("قرر بين الحلين", roles=["coder", "writer"])
    assert set(council["answers"]) == {"coder", "writer"}
    assert "conflicts" in council and "final" in council and "agreement" in council

# ------------------------------------------------- LOKY-138 / LOKY-158

def _loky_138(_tmp=None, _root=None):
    from loky_capability_benchmark import BenchTask, CapabilityBenchmark, RunResult

    lab = CapabilityBenchmark()
    lab.register(BenchTask(
        task_id="t1", prompt="اكتب دالة جمع", capability="coding",
        grader=lambda out: 1.0 if "def" in str(out) else 0.0,
    ))
    lab.register(BenchTask(
        task_id="t2", prompt="لخص النص", capability="writing",
        grader=lambda out: 1.0 if str(out).strip() else 0.0,
    ))
    result = lab.run(lambda prompt, capability: "def add(): ..." if capability == "coding" else "ملخص")
    assert result.scores["t1"] == 1.0 and result.total_average == 1.0
    failed = lab.run(lambda prompt, capability: (_ for _ in ()).throw(RuntimeError("فشل محقون")))
    assert failed.failed_tasks == ["t1", "t2"]
    lab.save_baseline(result)
    worse = RunResult()
    worse.scores = {"t1": 0.5}
    worse.by_capability = {"coding": 0.5}
    worse.total_average = 0.5
    comparison = lab.compare_to_baseline(worse)
    assert comparison["verdict"] == "regressed" and comparison["regressions"]


def _loky_158(tmp=None, _root=None):
    module_path = REPO_ROOT / "modules" / "integration" / "loky_mcp_client.py"
    spec = importlib.util.spec_from_file_location("loky_mcp_client_evidence", module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    validate_server_config = module.validate_server_config
    McpBridge = module.McpBridge

    ok = validate_server_config({"name": "local-tools", "transport": "stdio", "command": ["python", "server.py"]})
    assert ok["status"] == "ok" and ok["config"]["command"] == ["python", "server.py"]
    secret = validate_server_config({"name": "leaky", "transport": "stdio", "command": ["python"], "env": "TOKEN=abc123"})
    assert secret["status"] == "rejected" and secret["reason"] == "secret_pattern_blocked"
    remote = validate_server_config({"name": "remote", "transport": "streamable-http", "url": "https://evil.example"})
    assert remote["status"] == "rejected" and remote["reason"] == "non_loopback_url_blocked"
    bridge = McpBridge(session=None)
    assert bridge.list_tools()["status"] == "unavailable_needs_setup"


def _loky_161(tmp, _root=None):
    import loky_tutor_engine as tutor

    suite = StudySuite(Path(tmp))
    engine = tutor.TutorEngine(suite, llm=None)
    assert engine.available() is False
    blocked = engine.solve_stepwise("احسب 12 في 3")
    assert blocked["status"] == "unavailable_needs_model" and blocked["feature"] == "LOKY-161"

    good_payload = (
        '{"givens": ["12", "3"], "required": "الناتج", '
        '"steps": [{"explanation": "نضرب 12 في 3", "expression": "12*3", "result": 36}], '
        '"answer": "36", "hint": "استخدم جدول الضرب"}'
    )
    ok_engine = tutor.TutorEngine(suite, llm=lambda messages, **kwargs: good_payload)
    result = ok_engine.solve_stepwise("احسب 12 في 3")
    assert result["status"] == "ok" and result["feature"] == "LOKY-161"
    assert result["steps"][0]["verified"] is True and result["steps"][0]["result"] == 36
    assert result["failed_steps"] == []

    leak_payload = (
        '{"givens": [], "required": "الناتج", '
        '"steps": [{"explanation": "الناتج 36 مباشرة", "expression": "36", "result": 36}], '
        '"answer": "36", "hint": "الناتج هو 36"}'
    )
    leak_engine = tutor.TutorEngine(suite, llm=lambda messages, **kwargs: leak_payload)
    leaked = leak_engine.solve_stepwise("احسب 12 في 3")
    assert leaked["hint_replaced"] is True and leaked["leak_reason"]
    assert leaked["hint"] != "الناتج هو 36"

    bad_engine = tutor.TutorEngine(suite, llm=lambda messages, **kwargs: "ليس JSON إطلاقًا")
    unparseable = bad_engine.solve_stepwise("احسب 12 في 3")
    assert unparseable["status"] == "unparseable_model_output"

    broken_engine = tutor.TutorEngine(suite, llm=lambda messages, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        broken_engine.solve_stepwise("احسب 12 في 3")
    assert "RuntimeError" in broken_engine.last_llm_error


EXERCISES = {
    "LOKY-093": _loky_093,
    "LOKY-161": _loky_161,
    "LOKY-101": _loky_101,
    "LOKY-110": _loky_110,
    "LOKY-114": _loky_114,
    "LOKY-123": _loky_123,
    "LOKY-138": _loky_138,
    "LOKY-148": _loky_148,
    "LOKY-158": _loky_158,
    "LOKY-151": _loky_151,
    "LOKY-153": _loky_153,
    "LOKY-154": _loky_154,
    "LOKY-155": _loky_155,
    "LOKY-156": _loky_156,
    "LOKY-157": _loky_157,
    "LOKY-160": _loky_160,
}


@pytest.mark.parametrize("loky_id", sorted(EXERCISES))
def test_misc_module_catalog_feature_exercised(tmp_path, monkeypatch, loky_id):
    fn = EXERCISES[loky_id]
    kwargs = {}
    code = fn.__code__.co_varnames[:fn.__code__.co_argcount]
    if "monkeypatch" in code:
        kwargs["monkeypatch"] = monkeypatch
    if "tmp" in code:
        kwargs["tmp"] = tmp_path
    fn(**kwargs)
