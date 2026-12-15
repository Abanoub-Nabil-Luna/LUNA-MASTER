import json

import pytest
from loky_foundation import (
    EventBus, UnifiedMemoryStore, EvidenceLedger, SecurityPolicy,
    TaskOrchestrator, ActionToolRegistry, MultimodalAdapterRegistry,
    RuntimeResourceManager, ExtensionRegistry, ReliabilityMonitor,
    LOKYFoundation, CORE_SYSTEMS, AtomicJSONStore
)


def test_manifest_has_160_features_and_11_cores(tmp_path):
    project = tmp_path
    manifest = {
        "counts":{"approved_features":160},
        "features":[{"number":i} for i in range(1,161)],
        "core_systems":[{"id":str(i)} for i in range(11)]
    }
    (project/"LOKY_ARCHITECTURE_MANIFEST_AR.json").write_text(json.dumps(manifest),encoding="utf-8")
    foundation = LOKYFoundation(project)
    assert foundation.manifest_valid
    assert len(CORE_SYSTEMS) == 11


def test_event_bus_isolates_subscriber_errors():
    bus = EventBus()
    seen = []
    bus.subscribe("x", lambda event: (_ for _ in ()).throw(RuntimeError("bad")))
    bus.subscribe("x", lambda event: seen.append(event["event"]))
    errors = bus.emit("x", {})
    assert errors and seen == ["x"]


def test_memory_search_and_secret_rejection(tmp_path):
    memory = UnifiedMemoryStore(tmp_path/"memory.json")
    memory.add("المشروع يستخدم Python وPySide6", tags=["برمجة"])
    assert memory.search("Python", limit=2)
    try:
        memory.add("api_key=supersecret")
        assert False, "secrets must not be persisted"
    except ValueError:
        pass


def test_evidence_ledger_validates_scheme(tmp_path):
    ledger = EvidenceLedger(tmp_path/"evidence.json")
    ledger.add_source("Official docs","https://example.com",trust=0.9)
    try:
        ledger.add_source("bad","javascript:alert(1)")
        assert False, "unsafe uri scheme"
    except ValueError:
        pass


def test_high_risk_action_needs_single_use_approval(tmp_path):
    policy = SecurityPolicy(tmp_path)
    allowed, _ = policy.authorize("delete_file", "high")
    assert not allowed
    token = policy.request_approval("delete_file", "user requested", "high")
    assert policy.approve(token, True)
    assert policy.authorize("delete_file","high",token)[0]
    assert not policy.authorize("delete_file","high",token)[0]


def test_orchestrator_respects_dependencies_and_approval(tmp_path):
    policy = SecurityPolicy(tmp_path)
    bus = EventBus()
    orchestrator = TaskOrchestrator(tmp_path,policy,bus)
    ran = []
    orchestrator.register_handler("safe_step",lambda params: ran.append(params["value"]) or "ok")
    task = orchestrator.create_task("sample",[
        {"id":"a","title":"safe","action":"safe_step","params":{"value":1},"risk":"low"},
        {"id":"b","title":"delete","action":"safe_step","depends_on":["a"],"risk":"high","params":{"value":2}}
    ])
    assert [x["id"] for x in orchestrator.ready_steps(task["id"])] == ["a"]
    assert orchestrator.execute_step(task["id"],"b")["status"] == "blocked"
    assert orchestrator.execute_step(task["id"],"a")["status"] == "completed"
    waiting = orchestrator.execute_step(task["id"],"b")
    assert waiting["status"] == "waiting_approval"
    token=waiting["approval_token"]
    assert policy.approve(token,True)
    assert orchestrator.execute_step(task["id"],"b",token)["status"] == "completed"
    assert ran == [1,2]


def test_orchestrator_rejects_dependency_cycle(tmp_path):
    orch = TaskOrchestrator(tmp_path,SecurityPolicy(tmp_path),EventBus())
    try:
        orch.create_task("cycle",[{"id":"a","depends_on":["b"]},{"id":"b","depends_on":["a"]}])
        assert False, "cycle must be rejected"
    except ValueError:
        pass


def test_tool_registry_only_calls_registered_tool(tmp_path):
    registry = ActionToolRegistry(SecurityPolicy(tmp_path),EventBus())
    registry.register("add",lambda params:params["a"]+params["b"],risk="low")
    assert registry.invoke("add",{"a":2,"b":3}) == 5
    try:
        registry.invoke("not_registered",{})
        assert False
    except KeyError:
        pass


def test_multimodal_registry_requires_explicit_adapter():
    registry=MultimodalAdapterRegistry()
    try:
        registry.process("camera",b"data")
        assert False
    except RuntimeError:
        pass
    registry.register("image",lambda payload,**kwargs:{"bytes":len(payload)})
    assert registry.process("image",b"abc") == {"bytes":3}


def test_resource_profiles_are_conservative():
    low=RuntimeResourceManager.profile_for(4,1,95)
    high=RuntimeResourceManager.profile_for(32,16,10)
    assert low["max_parallel_jobs"] == 1 and low["defer_heavy_media"]
    assert high["max_parallel_jobs"] == 3


def test_extension_registry_is_metadata_only(tmp_path):
    registry=ExtensionRegistry(tmp_path/"extensions.json")
    item=registry.register("demo","1.0","test extension","")
    assert item["enabled"] is False and item["trusted"] is False
    assert "entrypoint" in item


def test_reliability_monitor_parses_without_execution(tmp_path):
    (tmp_path/"ok.py").write_text("x = 1\n",encoding="utf-8")
    (tmp_path/"bad.py").write_text("def broken(:\n",encoding="utf-8")
    result=ReliabilityMonitor(tmp_path).inspect_python_sources()
    assert result["files_checked"] == 2
    assert result["syntax_errors"] == 1


def test_catalog_report_lists_160_features(tmp_path):
    manifest = {
        "counts":{"approved_features":160},
        "features":[{"number":i,"name":f"ميزة {i}","group":"مجموعة 1"} for i in range(1,161)],
        "groups":[{"name":"مجموعة 1","count":160}]
    }
    (tmp_path/"LOKY_ARCHITECTURE_MANIFEST_AR.json").write_text(json.dumps(manifest),encoding="utf-8")
    foundation=LOKYFoundation(tmp_path)
    report=foundation.catalog_report()
    assert "160 ميزة" in report
    assert "160. ميزة 160" in report



def test_atomic_json_store_rejects_linked_paths_and_uses_safe_fallback(tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text('{"private": true}', encoding="utf-8")
    linked = tmp_path / "linked.json"
    try:
        linked.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    store = AtomicJSONStore(linked, {"default": True})
    assert store.read() == {"default": True}
    with pytest.raises(OSError, match="redirected JSON storage path"):
        store.write({"overwritten": True})
    assert json.loads(outside.read_text(encoding="utf-8")) == {"private": True}


def test_atomic_json_store_rejects_linked_parent_directory(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    linked_parent = tmp_path / "linked-parent"
    try:
        linked_parent.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")
    store = AtomicJSONStore(linked_parent / "memory.json", {"default": True})
    assert store.read() == {"default": True}
    with pytest.raises(OSError, match="redirected JSON storage path"):
        store.write({"unsafe": True})
    assert not (outside / "memory.json").exists()
