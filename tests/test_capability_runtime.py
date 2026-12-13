"""Tests for the unified, read-only capability registry."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from luna_capability_runtime import CapabilityRuntime




class FakeReminderManager:
    def __init__(self):
        self.rows = []

    def list_reminders(self):
        return list(self.rows)

    def add_reminder(self, message, when):
        row = {"id": "once-1", "message": message, "date_time": when, "status": "active"}
        self.rows.append(row)
        return row["id"]

    def add_recurring_reminder(self, message, schedule):
        row = {"id": "repeat-1", "message": message, "schedule": schedule, "status": "active"}
        self.rows.append(row)
        return row["id"]

    def pause_reminder(self, reminder_id):
        row = next((item for item in self.rows if item["id"] == reminder_id), None)
        if row is None or row.get("status") != "active":
            return False
        row["status"] = "paused"
        return True

    def resume_reminder(self, reminder_id):
        row = next((item for item in self.rows if item["id"] == reminder_id), None)
        if row is None or row.get("status") != "paused":
            return False
        row["status"] = "active"
        return True

    def cancel_reminder(self, reminder_id):
        before = len(self.rows)
        self.rows = [item for item in self.rows if item["id"] != reminder_id]
        return len(self.rows) != before


class FakeOrchestrator:
    def run_agent(self, role, task, context):
        return f"{role}:{task}:{context}"

    def council(self, task, context, roles=None):
        return {"task": task, "context": context, "roles": roles or []}


EXPECTED = {
    "agno", "aider", "browser_use", "crewai", "hermes_agent", "holix",
    "langgraph", "leon", "letta", "livekit_agents", "lobsterai", "markitdown",
    "mem0", "openhands", "openvoiceos", "openwakeword", "openeidon", "pipecat",
    "pydantic_ai", "pywinauto", "qwen_computer_use", "qwencleo_asr",
    "realtimestt", "statsforecast", "voicetut_tts", "windows_mcp",
    "hardware_intelligence", "network_intelligence",
    "background_voice_listener", "speaker_recognition", "meeting_notes",
    "overlapping_speech", "cinematic_tts", "screen_ocr",
    "docling",
    "data_science",
    "windows_sandbox",
    "wasm_plugin_runtime",
    "duckdb_analytics",
    "outbound_credential_guard",
    "git_worktrees",
}


def test_capability_registry_covers_all_reviewed_projects():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1])
    rows = runtime.snapshot()
    assert {row["key"] for row in rows} == EXPECTED
    assert all(row["name"] and row["state"] and row["detail"] for row in rows)


def test_optional_wasm_plugin_runtime_is_truthfully_reported():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    rows = {row["key"]: row for row in runtime.snapshot()}
    row = rows["wasm_plugin_runtime"]
    assert row["state"] in {"partial", "needs_setup"}
    assert "لا يوجد fallback" in row["detail"]
    assert "callbacks" in row["detail"]
    assert "pyeryx" in row["runtime"]


def test_capability_status_is_json_and_can_filter_by_key():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1])
    payload = json.loads(runtime.status_text())
    assert len(payload) == len(EXPECTED)
    filtered = json.loads(runtime.status_text("mem0"))
    assert [row["key"] for row in filtered] == ["mem0"]


def test_capability_runtime_is_wired_through_the_single_integration_hub():
    root = Path(__file__).resolve().parents[1]
    main = (root / "main.py").read_text(encoding="utf-8")
    # أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
    # مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
    main += '\n' + (root / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8') + '\n' + (root / 'modules' / 'services' / 'commands.py').read_text(encoding='utf-8')
    integrations = (root / "modules" / "core" / "integrations" / "luna_integrations.py").read_text(encoding="utf-8")
    required_main = (
        "for spec in INTEGRATIONS.tool_specs():",
        "INTEGRATIONS.bind_semantic_memory(MEMORY_PLUS)",
        "INTEGRATIONS.bind_agent_orchestrator(AGENT_ORCHESTRATOR)",
        "INTEGRATIONS.bind_reminder_manager(proactive)",
        "app.aboutToQuit.connect(INTEGRATIONS.close)",
    )
    assert all(item in main for item in required_main)
    assert "specs.extend(self._capability_runtime.tool_specs())" in integrations
    assert "from luna_capability_runtime import CapabilityRuntime" in integrations


def test_agent_skill_tools_are_local_and_read_only():
    from loky_skills import SkillRegistry

    root = Path(__file__).resolve().parents[1]
    registry = SkillRegistry(builtin_roots=(root / "skills",))
    specs = {item["name"]: item for item in registry.tool_specs()}
    for name in ("list_skills", "use_skill", "read_skill_resource"):
        item = specs[name]
        assert item["risk"] == "read"
        assert item["always_confirm"] is False
    installed = specs["list_skills"]["fn"]({})
    for name in ("holix-cron", "holix-extensions", "holix-sdd-propose",
                 "holix-self-diagnose", "holix-subagents", "web-researcher"):
        assert name in installed

def test_proactive_reminders_are_exposed_as_confirmed_local_tools():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1])
    manager = FakeReminderManager()
    runtime.bind_reminder_manager(manager)
    specs = {item["name"]: item for item in runtime.tool_specs()}
    assert {"list_luna_reminders", "add_luna_reminder", "add_luna_recurring_reminder", "pause_luna_reminder", "resume_luna_reminder", "cancel_luna_reminder"} <= set(specs)
    assert specs["list_luna_reminders"]["local_only"] is True
    assert specs["list_luna_reminders"]["risk"] == "read"
    assert specs["add_luna_reminder"]["risk"] == "write"
    assert specs["add_luna_reminder"]["always_confirm"] is True
    assert specs["add_luna_reminder"]["permission"] == "fs_write"
    created = json.loads(specs["add_luna_reminder"]["fn"]({"message": "meeting", "date_time": "2026-12-06T09:00:00+02:00"}))
    assert created["id"] == "once-1"
    recurring = json.loads(specs["add_luna_recurring_reminder"]["fn"]({"message": "water", "schedule": "كل يوم الساعة 9 صباحا"}))
    assert recurring["id"] == "repeat-1"
    assert specs["pause_luna_reminder"]["always_confirm"] is True
    assert specs["pause_luna_reminder"]["permission"] == "fs_write"
    assert specs["resume_luna_reminder"]["always_confirm"] is True
    assert specs["resume_luna_reminder"]["permission"] == "fs_write"
    assert json.loads(specs["pause_luna_reminder"]["fn"]({"id": "once-1"}))["paused"] is True
    assert json.loads(specs["resume_luna_reminder"]["fn"]({"id": "once-1"}))["resumed"] is True
    assert json.loads(specs["list_luna_reminders"]["fn"]({}))[0]["message"] == "meeting"
    assert json.loads(specs["cancel_luna_reminder"]["fn"]({"id": "once-1"}))["cancelled"] is True


def test_persistent_subagent_tools_reuse_orchestrator_and_require_approval(tmp_path):
    runtime = CapabilityRuntime(project_root=tmp_path)
    runtime.bind_agent_orchestrator(FakeOrchestrator())
    specs = {item["name"]: item for item in runtime.tool_specs()}

    expected = {
        "create_luna_subagent_task",
        "run_luna_subagent_task",
        "list_luna_subagent_tasks",
        "get_luna_subagent_task",
        "cancel_luna_subagent_task",
    }
    assert expected <= set(specs)

    assert specs["create_luna_subagent_task"]["always_confirm"] is True
    assert specs["create_luna_subagent_task"]["permission"] == "fs_write"
    assert specs["create_luna_subagent_task"]["local_only"] is True

    assert specs["run_luna_subagent_task"]["risk"] == "costly"
    assert specs["run_luna_subagent_task"]["always_confirm"] is True
    assert specs["run_luna_subagent_task"]["permission"] == "fs_write"
    assert specs["run_luna_subagent_task"]["local_only"] is False

    for name in ("list_luna_subagent_tasks", "get_luna_subagent_task"):
        assert specs[name]["risk"] == "read"
        assert specs[name]["always_confirm"] is False
        assert specs[name]["local_only"] is True

    assert specs["cancel_luna_subagent_task"]["always_confirm"] is True
    assert specs["cancel_luna_subagent_task"]["permission"] == "fs_write"

    created = json.loads(specs["create_luna_subagent_task"]["fn"]({
        "role": "researcher",
        "task": "لخص الأدلة",
        "context": "سياق مختصر",
    }))
    assert created["created"] is True
    assert created["status"] == "queued"

    completed = json.loads(specs["run_luna_subagent_task"]["fn"]({"id": created["id"]}))
    assert completed["status"] == "completed"
    assert completed["result"] == "researcher:لخص الأدلة:سياق مختصر"

    listed = json.loads(specs["list_luna_subagent_tasks"]["fn"]({"limit": 5}))
    assert listed[0]["id"] == created["id"]
    fetched = json.loads(specs["get_luna_subagent_task"]["fn"]({"id": created["id"]}))
    assert fetched["status"] == "completed"
    assert fetched["task"] == "لخص الأدلة"


def test_specialist_delegation_uses_the_existing_orchestrator():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1])
    runtime.bind_agent_orchestrator(FakeOrchestrator())
    specs = {item["name"]: item for item in runtime.tool_specs()}
    assert specs["delegate_luna_specialist"]["local_only"] is False
    assert specs["delegate_luna_specialist"]["risk"] == "read"
    delegated = json.loads(specs["delegate_luna_specialist"]["fn"]({"role": "researcher", "task": "explain"}))
    assert delegated["agent"] == "researcher"
    assert delegated["answer"] == "researcher:explain:"
    assert specs["run_luna_agent_council"]["risk"] == "costly"
    assert specs["run_luna_agent_council"]["always_confirm"] is True
    assert specs["run_luna_agent_council"]["local_only"] is False


def test_outbound_credential_guard_is_reported_as_adapted():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1])
    row = {item["key"]: item for item in runtime.snapshot()}["outbound_credential_guard"]
    assert row["state"] == "adapted"
    assert "outbound_guard.py" in row["runtime"]
    assert "heuristic" in row["detail"]


def test_system_and_network_diagnostic_tools_are_permission_scoped(tmp_path):
    runtime = CapabilityRuntime(project_root=tmp_path)
    specs = {item["name"]: item for item in runtime.tool_specs()}

    assert {"luna_system_health", "luna_network_interfaces", "luna_test_internet_connectivity"} <= set(specs)
    for name in ("luna_system_health", "luna_network_interfaces"):
        assert specs[name]["risk"] == "read"
        assert specs[name]["local_only"] is True
        assert specs[name]["always_confirm"] is False

    internet = specs["luna_test_internet_connectivity"]
    assert internet["risk"] == "read"
    assert internet["local_only"] is False
    assert internet["always_confirm"] is True
    assert internet["permission"] == "network"
    assert "1.1.1.1:443" in internet["description"]


def test_hardware_and_network_capability_rows_are_truthful():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    rows = {row["key"]: row for row in runtime.snapshot()}
    assert rows["hardware_intelligence"]["state"] in {"partial", "needs_setup"}
    assert "luna_system_diagnostics.py" in rows["hardware_intelligence"]["runtime"]
    assert rows["network_intelligence"]["state"] in {"partial", "needs_setup"}
    assert "TCP" in rows["network_intelligence"]["detail"]


def test_local_csv_analysis_tool_requires_privacy_approval_and_returns_aggregates(tmp_path):
    source = tmp_path / "dataset.csv"
    source.write_text("revenue,team\n10,Alpha\n20,Beta\n", encoding="utf-8")

    runtime = CapabilityRuntime(project_root=tmp_path, env={})
    specs = {item["name"]: item for item in runtime.tool_specs()}
    tool = specs["analyze_local_csv"]

    assert tool["risk"] == "read"
    assert tool["always_confirm"] is True
    assert tool["permission"] == "privacy_read"
    assert tool["local_only"] is True

    result = json.loads(tool["fn"]({"path": str(source)}))
    assert result["rows_analyzed"] == 2
    assert result["columns"] == 2
    assert result["columns_profile"][0]["statistics"]["mean"] == 15.0
    assert "Alpha" not in json.dumps(result)
    assert "Beta" not in json.dumps(result)


def test_local_csv_analysis_tool_is_not_registered_when_analyzer_unavailable(tmp_path):
    runtime = CapabilityRuntime(project_root=tmp_path, env={})
    runtime._data_analyzer = None
    specs = {item["name"] for item in runtime.tool_specs()}
    assert "analyze_local_csv" not in specs


def test_windows_sandbox_status_and_tools_are_registered_without_auto_launch(tmp_path):
    from luna_windows_sandbox import LunaWindowsSandbox

    runtime = CapabilityRuntime(project_root=tmp_path, env={})
    sandbox_executable = tmp_path / "WindowsSandbox.exe"
    sandbox_executable.write_bytes(b"test stub")
    runtime._windows_sandbox = LunaWindowsSandbox(
        tmp_path,
        tmp_path / "data" / "state" / "windows_sandbox",
        windows=True,
        sandbox_executable=sandbox_executable,
        home=tmp_path,
    )

    rows = {row["key"]: row for row in runtime.snapshot()}
    assert rows["windows_sandbox"]["state"] == "configured"
    assert "luna_windows_sandbox.py" in rows["windows_sandbox"]["runtime"]
    specs = {item["name"]: item for item in runtime.tool_specs()}
    status = specs["windows_sandbox_status"]
    assert status["risk"] == "read"
    assert status["local_only"] is True
    assert status["always_confirm"] is False

    prepare = specs["prepare_windows_sandbox_workspace"]
    assert prepare["risk"] == "write"
    assert prepare["local_only"] is True
    assert prepare["always_confirm"] is True
    assert prepare["permission"] == "fs_write"
    assert "NEVER launches" in prepare["description"]

    source = tmp_path / "workspace"
    source.mkdir()
    (source / "app.py").write_text("print('sandbox')", encoding="utf-8")
    result = json.loads(prepare["fn"]({"workspace": str(source)}))
    assert result["launched"] is False
    assert Path(result["config"]).is_file()
    assert Path(result["input_snapshot"]).is_dir()
    assert "لم يشغّل Sandbox" in result["manual_action_required"]


def test_docling_status_requires_explicit_offline_setup(tmp_path, monkeypatch):
    runtime = CapabilityRuntime(project_root=tmp_path, env={})
    row = {item["key"]: item for item in runtime.snapshot()}["docling"]
    assert row["state"] == "needs_setup"
    assert "requirements-docling.txt" in row["runtime"]
    assert "الاتصالات البعيدة معطلة" in row["detail"]

    env = {
        "VEIO_DOCUMENT_BACKEND": "docling",
        "DOCLING_ARTIFACTS_PATH": str(tmp_path),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
    configured = CapabilityRuntime(project_root=tmp_path, env=env)
    # Configuration can be complete only when the optional package is installed.
    configured_row = {item["key"]: item for item in configured.snapshot()}["docling"]
    assert configured_row["state"] in {"configured", "needs_setup"}


def test_voice_capability_rows_describe_optional_sidecars():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    rows = {row["key"]: row for row in runtime.snapshot()}
    assert "luna_voice_gateway.py" in rows["livekit_agents"]["runtime"]
    assert "luna_voice_gateway.py" in rows["pipecat"]["runtime"]
    assert "LiveKit" in rows["livekit_agents"]["detail"]
    assert "Piper" in rows["pipecat"]["detail"]


class FakeSemanticMemory:
    def __init__(self):
        self.rows = []

    def search(self, query, limit=5, kind=None, project=None):
        rows = [row for row in self.rows if query.casefold() in row["text"].casefold()]
        return rows[:limit]

    def add(self, text, kind="semantic", project="personal", source="user"):
        if "secret" in text.lower():
            return {"action": "rejected", "reason": "sensitive"}
        row = {"id": "memory-1", "text": text, "kind": kind, "project": project, "source": source}
        self.rows.append(row)
        return {"action": "added", "item": row}

    def learn_from_correction(self, wrong, right, project="personal"):
        return self.add(f"تصحيح: {wrong} => {right}", "procedural", project, "correction")

    def forget(self, keyword):
        before = len(self.rows)
        self.rows = [row for row in self.rows if keyword not in row["text"]]
        return before - len(self.rows)

    def consolidate(self):
        return {"merged": 0, "total": len(self.rows)}

    def stats(self):
        return {"total": len(self.rows)}


def test_semantic_memory_tools_are_bound_to_the_shared_memory_and_permissioned():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1])
    memory = FakeSemanticMemory()
    runtime.bind_semantic_memory(memory)
    specs = {item["name"]: item for item in runtime.tool_specs()}
    assert {
        "search_luna_memory", "save_luna_memory", "record_luna_memory_correction",
        "forget_luna_memory", "consolidate_luna_memory", "luna_memory_stats",
    } <= set(specs)
    for name in ("search_luna_memory", "luna_memory_stats"):
        assert specs[name]["risk"] == "read"
        assert specs[name]["always_confirm"] is False
    for name in ("save_luna_memory", "record_luna_memory_correction",
                 "forget_luna_memory", "consolidate_luna_memory"):
        assert specs[name]["risk"] == "write"
        assert specs[name]["always_confirm"] is True
        assert specs[name]["permission"] == "memory_write"
        assert specs[name]["local_only"] is True

    saved = json.loads(specs["save_luna_memory"]["fn"]({
        "text": "يفضل المستخدم شرح الخطوات قبل التنفيذ",
        "kind": "user",
        "project": "personal",
    }))
    assert saved["action"] == "added"
    results = json.loads(specs["search_luna_memory"]["fn"]({"query": "شرح الخطوات"}))
    assert results["count"] == 1
    correction = json.loads(specs["record_luna_memory_correction"]["fn"]({
        "wrong": "التفضيل القديم", "right": "التفضيل الصحيح"
    }))
    assert correction["action"] == "added"
    forgotten = json.loads(specs["forget_luna_memory"]["fn"]({"keyword": "شرح الخطوات"}))
    assert forgotten["deleted"] == 1
    assert json.loads(specs["luna_memory_stats"]["fn"]({}))["total"] == 1


def test_optional_voice_service_manager_tools_are_registered_with_gates():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    specs = {item["name"]: item for item in runtime.tool_specs()}
    assert {"luna_voice_services_status", "start_luna_voice_service", "stop_luna_voice_service"} <= set(specs)
    assert specs["luna_voice_services_status"]["risk"] == "read"
    assert specs["luna_voice_services_status"]["local_only"] is True
    assert specs["start_luna_voice_service"]["risk"] == "costly"
    assert specs["start_luna_voice_service"]["always_confirm"] is True
    assert specs["start_luna_voice_service"]["permission"] == "network"
    assert specs["start_luna_voice_service"]["local_only"] is False
    assert specs["stop_luna_voice_service"]["risk"] == "write"
    assert specs["stop_luna_voice_service"]["always_confirm"] is True
    assert specs["stop_luna_voice_service"]["permission"] == "shell"
    assert specs["stop_luna_voice_service"]["local_only"] is True


def test_voice_service_manager_rejects_unknown_service_without_starting_processes():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    manager = runtime._voice_services
    assert manager is not None
    with pytest.raises(Exception):
        manager.start("unknown")
    assert manager.status()["livekit"]["state"] == "not_managed"
    assert manager.status()["pipecat"]["state"] == "not_managed"


def test_voice_state_distinguishes_configured_from_running():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    assert runtime._voice_state("livekit", installed=False, configured=False) == "needs_setup"
    assert runtime._voice_state("livekit", installed=True, configured=False) == "partial"
    assert runtime._voice_state("livekit", installed=True, configured=True) == "configured"


def test_capability_runtime_exposes_local_voice_status_without_starting_services():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    data = json.loads(runtime.voice_services_status_text())
    assert {"gateway", "livekit", "pipecat"} <= set(data)
    assert data["livekit"]["state"] == "not_managed"
    assert data["pipecat"]["state"] == "not_managed"



def test_computer_use_requires_platform_runtime_and_vision_key():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    rows = {row["key"]: row for row in runtime.snapshot()}
    assert rows["qwen_computer_use"]["state"] == "needs_setup"
    assert "GEMINI_API_KEY" in rows["qwen_computer_use"]["detail"]



def test_third_party_full_snapshots_are_classified_separately_from_native_adapters():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    rows = {row["key"]: row for row in runtime.snapshot()}
    assert rows["openeidon"]["state"] == "adapted"
    assert rows["lobsterai"]["state"] == "adapted"
    assert rows["markitdown"]["state"] in {"configured", "needs_setup"}
    assert rows["statsforecast"]["state"] in {"configured", "needs_setup"}


def test_forecasting_tool_is_local_only_and_has_a_bounded_input_contract():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parents[1], env={})
    specs = {row["name"]: row for row in runtime.tool_specs()}
    forecast = specs["forecast_time_series"]
    assert forecast["local_only"] is True
    assert forecast["risk"] == "read"
    assert forecast["always_confirm"] is False
    assert "8-5000" in forecast["params"]["values"]
    result = forecast["fn"]({"values": [1, 2, 3]})
    assert "8 إلى 5000" in result

def test_optional_audio_backends_require_existing_local_assets_for_configured_state(tmp_path):
    root = Path(__file__).resolve().parents[1]
    runtime = CapabilityRuntime(
        project_root=root,
        env={
            "LOKY_ASR_BACKEND": "qwencleo",
            "LOKY_QWENCLEO_MODEL_PATH": "",
            "LOKY_TTS_BACKEND": "voicetut",
            "LOKY_VOICETUT_MODEL_PATH": "",
            "LOKY_REALTIME_STT_MODEL_PATH": "",
        },
    )
    rows = {row["key"]: row for row in runtime.snapshot()}
    assert rows["qwencleo_asr"]["state"] == "needs_setup"
    assert rows["voicetut_tts"]["state"] == "needs_setup"
    assert rows["realtimestt"]["state"] == "adapted"


def test_optional_audio_backends_recognize_local_checkpoint_paths(tmp_path):
    root = Path(__file__).resolve().parents[1]
    qwen = tmp_path / "qwen"
    voicetut = tmp_path / "voicetut"
    realtime = tmp_path / "realtime"
    qwen.mkdir()
    (voicetut / "reference_speakers").mkdir(parents=True)
    (voicetut / "reference_speakers" / "references.json").write_text("[]", encoding="utf-8")
    realtime.mkdir()
    runtime = CapabilityRuntime(
        project_root=root,
        env={
            "LOKY_ASR_BACKEND": "qwencleo",
            "LOKY_QWENCLEO_MODEL_PATH": str(qwen),
            "LOKY_TTS_BACKEND": "voicetut",
            "LOKY_VOICETUT_MODEL_PATH": str(voicetut),
            "LOKY_REALTIME_STT_MODEL_PATH": str(realtime),
        },
    )
    rows = {row["key"]: row for row in runtime.snapshot()}
    assert rows["qwencleo_asr"]["state"] in {"configured", "needs_setup"}
    assert rows["voicetut_tts"]["state"] in {"configured", "needs_setup"}
    assert rows["realtimestt"]["state"] == "adapted"


def test_duckdb_dataset_tool_is_optional_local_aggregate_only_and_approval_gated(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    source = tmp_path / "dataset.parquet"
    connection = duckdb.connect()
    try:
        connection.execute("CREATE TABLE sample (region VARCHAR, amount INTEGER)")
        connection.execute("INSERT INTO sample VALUES ('North', 10), ('South', 20)")
        connection.table("sample").write_parquet(str(source))
    finally:
        connection.close()

    runtime = CapabilityRuntime(project_root=tmp_path, env={})
    tool = {
        item["name"]: item for item in runtime.tool_specs()
    }.get("analyze_local_dataset_duckdb")
    assert tool is not None
    assert tool["risk"] == "read"
    assert tool["always_confirm"] is True
    assert tool["permission"] == "privacy_read"
    assert tool["local_only"] is True
    assert set(tool["params"]) == {"path"}

    result = json.loads(tool["fn"]({"path": str(source)}))
    assert result["format"] == "parquet"
    assert result["rows_analyzed"] == 2
    assert "North" not in json.dumps(result)
    assert "South" not in json.dumps(result)
    amount = next(row for row in result["columns_profile"] if row["name"] == "amount")
    assert amount["statistics"]["mean"] == 15.0


def test_duckdb_dataset_tool_is_not_registered_without_analyzer(tmp_path):
    runtime = CapabilityRuntime(project_root=tmp_path, env={})
    runtime._duckdb_analyzer = None
    names = {item["name"] for item in runtime.tool_specs()}
    assert "analyze_local_dataset_duckdb" not in names
