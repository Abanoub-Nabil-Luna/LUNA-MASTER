from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_plugin_runtime import (  # noqa: E402
    MAX_INPUT_BYTES,
    MAX_MEMORY_BYTES,
    MAX_RESULT_BYTES,
    MAX_SOURCE_BYTES,
    PluginApprovalRequired,
    PluginExecutionError,
    PluginRuntimeUnavailable,
    PluginValidationError,
    WasmPluginRuntime,
)


def _plugin(root: Path, *, source: str = "def main(payload):\n    return {'echo': payload}\n",
            capabilities=None, entrypoint="plugin.py", plugin_id="com.example.echo") -> Path:
    folder = root / plugin_id
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "veio-plugin.json").write_text(
        json.dumps({
            "schema_version": 1,
            "id": plugin_id,
            "name": "Echo plugin",
            "version": "1.2.3",
            "api_version": "1",
            "description": "A test plugin.",
            "entrypoint": entrypoint,
            "capabilities": [] if capabilities is None else capabilities,
        }),
        encoding="utf-8",
    )
    (folder / "plugin.py").write_text(source, encoding="utf-8")
    return folder


class FakeLimits:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeSandbox:
    instances = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.program = None
        self.__class__.instances.append(self)

    def execute(self, program):
        self.program = program
        return SimpleNamespace(
            result={"answer": 42, "ok": True},
            result_error=None,
            stdout="plugin output",
            stderr="",
            duration_ms=3.5,
            peak_memory_bytes=1024,
        )


def _fake_engine():
    FakeSandbox.instances = []
    return SimpleNamespace(Sandbox=FakeSandbox, ResourceLimits=FakeLimits)


def test_inspect_plugin_validates_manifest_without_executing(tmp_path):
    _plugin(tmp_path)
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    info = runtime.inspect_plugin("com.example.echo")
    assert info["name"] == "Echo plugin"
    assert info["capabilities"] == []
    assert info["execution_enabled"] is False
    assert len(info["source_sha256"]) == 64
    assert FakeSandbox.instances == []


def test_execution_requires_approval_and_does_not_start_guest(tmp_path):
    _plugin(tmp_path)
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginApprovalRequired):
        runtime.execute("com.example.echo", {"hello": "world"})
    assert FakeSandbox.instances == []


def test_execution_denial_and_approval_callback_errors_fail_closed(tmp_path):
    _plugin(tmp_path)
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginApprovalRequired):
        runtime.execute("com.example.echo", {}, authorize_request=lambda _request: False)

    def broken(_request):
        raise RuntimeError("approval UI failed")

    with pytest.raises(PluginApprovalRequired):
        runtime.execute("com.example.echo", {}, authorize_request=broken)
    assert FakeSandbox.instances == []


def test_execution_binds_approval_to_code_and_input_hashes(tmp_path):
    _plugin(tmp_path)
    engine = _fake_engine()
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=engine)
    seen = []

    result = runtime.execute(
        "com.example.echo",
        {"hello": "عالم"},
        authorize_request=lambda request: seen.append(request) or True,
    )

    assert len(seen) == 1
    assert seen[0].plugin_id == "com.example.echo"
    assert seen[0].input_bytes > 0
    assert len(seen[0].source_sha256) == 64
    assert len(seen[0].input_sha256) == 64
    assert result["result"] == {"answer": 42, "ok": True}
    assert result["runtime"] == "eryx-wasm"
    assert result["capabilities"] == []
    assert result["stdout"] == "plugin output"


def test_guest_engine_is_created_with_no_host_capabilities_and_bounded_limits(tmp_path):
    _plugin(tmp_path)
    engine = _fake_engine()
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=engine)
    runtime.execute("com.example.echo", {}, authorize_request=lambda _request: True)

    kwargs = FakeSandbox.instances[0].kwargs
    assert kwargs["language"] == "python"
    assert kwargs["network"] is None
    assert kwargs["callbacks"] is None
    assert kwargs["mcp"] is None
    assert kwargs["secrets"] is None
    assert kwargs["env"] is None
    assert kwargs["volumes"] is None
    assert kwargs["result_variable"] == "__veio_result"
    limits = kwargs["resource_limits"].kwargs
    assert limits["execution_timeout_ms"] == 5000
    assert limits["callback_timeout_ms"] == 1000
    assert limits["max_memory_bytes"] == MAX_MEMORY_BYTES


def test_guest_receives_json_payload_as_data_not_executable_source(tmp_path):
    _plugin(tmp_path, source="def main(payload):\n    return {'received': payload['text']}\n")
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    runtime.execute(
        "com.example.echo",
        {"text": "'); import os; print('not host code"},
        authorize_request=lambda _request: True,
    )
    program = FakeSandbox.instances[0].program
    assert "not host code" in program
    assert "main(__veio_runtime_json.loads(__veio_input_json))" in program


@pytest.mark.parametrize("plugin_id", ["../escape", "UpperCase", "bad/name", ""])
def test_invalid_plugin_ids_are_rejected(tmp_path, plugin_id):
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin(plugin_id)


def test_unknown_manifest_fields_and_nonempty_capabilities_are_rejected(tmp_path):
    folder = _plugin(tmp_path)
    manifest_path = folder / "veio-plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["host_access"] = True
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin("com.example.echo")

    manifest.pop("host_access")
    manifest["capabilities"] = ["filesystem"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin("com.example.echo")


def test_manifest_entrypoint_is_fixed_to_one_python_file(tmp_path):
    _plugin(tmp_path, entrypoint="../outside.py")
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin("com.example.echo")


def test_manifest_id_must_match_the_plugin_folder(tmp_path):
    folder = _plugin(tmp_path)
    path = folder / "veio-plugin.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["id"] = "com.example.other"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin("com.example.echo")


def test_symlinked_plugin_files_are_rejected(tmp_path):
    folder = _plugin(tmp_path)
    external = tmp_path / "external.py"
    external.write_text("def main(payload): return payload\n", encoding="utf-8")
    source = folder / "plugin.py"
    source.unlink()
    try:
        source.symlink_to(external)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation is unavailable on this platform.")
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin("com.example.echo")


def test_source_manifest_and_input_size_limits_are_enforced(tmp_path):
    folder = _plugin(tmp_path)
    (folder / "plugin.py").write_text("#" + ("x" * MAX_SOURCE_BYTES), encoding="utf-8")
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin("com.example.echo")

    folder = _plugin(tmp_path / "other")
    (folder / "veio-plugin.json").write_text(" " * (16 * 1024 + 1), encoding="utf-8")
    runtime = WasmPluginRuntime(tmp_path / "other", sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.inspect_plugin("com.example.echo")

    folder = _plugin(tmp_path / "payload")
    runtime = WasmPluginRuntime(tmp_path / "payload", sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        runtime.execute(
            "com.example.echo", {"text": "x" * MAX_INPUT_BYTES},
            authorize_request=lambda _request: True,
        )


def test_non_json_and_oversized_results_are_rejected(tmp_path):
    _plugin(tmp_path)
    class InvalidResultSandbox(FakeSandbox):
        def execute(self, _program):
            return SimpleNamespace(result={"large": "x" * MAX_RESULT_BYTES}, result_error=None)

    engine = SimpleNamespace(Sandbox=InvalidResultSandbox, ResourceLimits=FakeLimits)
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=engine)
    with pytest.raises(PluginExecutionError):
        runtime.execute("com.example.echo", {}, authorize_request=lambda _request: True)


def test_missing_eryx_runtime_fails_closed_without_subprocess_fallback(tmp_path, monkeypatch):
    _plugin(tmp_path)
    runtime = WasmPluginRuntime(tmp_path)
    monkeypatch.setitem(sys.modules, "eryx", None)
    with pytest.raises(PluginRuntimeUnavailable):
        runtime.execute("com.example.echo", {}, authorize_request=lambda _request: True)


def test_guest_runtime_errors_are_sanitized(tmp_path):
    _plugin(tmp_path)

    class BrokenSandbox(FakeSandbox):
        def execute(self, _program):
            raise RuntimeError("private guest traceback text")

    engine = SimpleNamespace(Sandbox=BrokenSandbox, ResourceLimits=FakeLimits)
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=engine)
    with pytest.raises(PluginExecutionError) as exc:
        runtime.execute("com.example.echo", {}, authorize_request=lambda _request: True)
    assert "private guest traceback text" not in str(exc.value)


def test_plugin_result_must_be_json_serializable_and_finite(tmp_path):
    _plugin(tmp_path)

    class NonFiniteSandbox(FakeSandbox):
        def execute(self, _program):
            return SimpleNamespace(result={"value": float("nan")}, result_error=None)

    engine = SimpleNamespace(Sandbox=NonFiniteSandbox, ResourceLimits=FakeLimits)
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=engine)
    with pytest.raises(PluginExecutionError):
        runtime.execute("com.example.echo", {}, authorize_request=lambda _request: True)


def test_guest_source_is_never_imported_into_the_host_process(tmp_path):
    marker = tmp_path / "host-imported.txt"
    source = (
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('host import happened')\n"
        "def main(payload): return payload\n"
    )
    _plugin(tmp_path, source=source)
    runtime = WasmPluginRuntime(tmp_path, sandbox_module=_fake_engine())
    runtime.inspect_plugin("com.example.echo")
    assert not marker.exists()


def test_stdlib_and_limits_are_declared_in_one_runtime_contract():
    from loky_plugin_runtime import (
        CALLBACK_TIMEOUT_MS, EXECUTION_TIMEOUT_MS, MAX_MEMORY_BYTES,
    )
    assert EXECUTION_TIMEOUT_MS == 5000
    assert CALLBACK_TIMEOUT_MS == 1000
    assert MAX_MEMORY_BYTES == 128 * 1024 * 1024



def test_plugin_install_is_atomic_and_copies_only_the_two_contract_files(tmp_path):
    source_root = tmp_path / "source"
    source_folder = _plugin(source_root)
    installed_root = tmp_path / "installed"
    runtime = WasmPluginRuntime(installed_root, sandbox_module=_fake_engine())

    preview = runtime.preview_plugin_directory(source_folder)
    installed = runtime.install_plugin_directory(
        source_folder,
        expected_source_sha256=preview["source_sha256"],
    )

    plugin_folder = installed_root / "com.example.echo"
    assert installed["source_sha256"] == preview["source_sha256"]
    assert sorted(item.name for item in plugin_folder.iterdir()) == [
        "plugin.py", "veio-plugin.json"
    ]
    assert runtime.list_plugins()[0]["id"] == "com.example.echo"
    assert runtime.remove_plugin("com.example.echo") is True
    assert not plugin_folder.exists()


def test_plugin_install_refuses_source_changed_after_preview(tmp_path):
    source_root = tmp_path / "source"
    source_folder = _plugin(source_root)
    runtime = WasmPluginRuntime(tmp_path / "installed", sandbox_module=_fake_engine())
    preview = runtime.preview_plugin_directory(source_folder)
    (source_folder / "plugin.py").write_text(
        "def main(payload): return {'changed': True}\n", encoding="utf-8"
    )
    with pytest.raises(PluginValidationError, match="changed after preview"):
        runtime.install_plugin_directory(
            source_folder,
            expected_source_sha256=preview["source_sha256"],
        )


def test_plugin_runtime_reads_the_real_eryx_result_text_properties():
    actual_api_result = SimpleNamespace(
        stdout=b"guest stdout\n",
        stderr=b"guest stderr\n",
        stdout_text="guest stdout\n",
        stderr_text="guest stderr\n",
    )
    assert WasmPluginRuntime._result_text(
        actual_api_result, "stdout_text", "stdout"
    ) == "guest stdout\n"
    assert WasmPluginRuntime._result_text(
        actual_api_result, "stderr_text", "stderr"
    ) == "guest stderr\n"


def test_extensions_center_exposes_python_plugins_only_through_eryx_and_central_gate():
    ui_path = ROOT / "modules" / "ui" / "veio_extensions_center.py"
    main_path = ROOT / "main.py"
    ui = ui_path.read_text(encoding="utf-8")
    from main_source import main_source as _main_source
    main = _main_source()

    assert 'tabs.addTab(plugins_page, "إضافات Python")' in ui
    assert "plugin_runtime.execute(" not in ui
    assert "_PluginExecutionWorker(plugin_runtime, plugin_id, payload, authorize)" in ui
    assert "authorize_plugin_execution(request, dialog)" in ui
    assert "network=None" not in ui  # capabilities are enforced in the runtime, not UI flags
    assert "def _confirm_plugin_execution(request, parent=None):" in main
    assert "'plugin_execute'" in main
    assert "_EXECUTION_GATE.require('plugin_execute', description, origin='user')" in main


def test_marketplace_vetting_fails_closed(tmp_path):
    from loky_plugin_runtime import vet_marketplace_catalog, vet_marketplace_entry

    good = {
        "id": "com.example.echo", "version": "1.0.0",
        "origin_url": "https://marketplace.example/plugins/echo",
        "source_sha256": "a" * 64, "capabilities": [],
    }
    assert vet_marketplace_entry(good)["verdict"] == "eligible_for_preview"

    bad_cases = [
        None,
        {},
        {**good, "id": "bad id!"},
        {**good, "version": "not-semver"},
        {**good, "origin_url": "http://insecure.example/x"},
        {**good, "origin_url": "file:///etc/passwd"},
        {**good, "source_sha256": "short"},
        {**good, "source_sha256": "A" * 64},
        {**good, "capabilities": ["network"]},
    ]
    for bad in bad_cases:
        assert vet_marketplace_entry(bad)["verdict"] == "refused", bad

    catalog = vet_marketplace_catalog([good, bad_cases[2]])
    assert catalog["verdict"] == "reviewed"
    assert len(catalog["eligible"]) == 1 and len(catalog["refused"]) == 1
    assert vet_marketplace_catalog("nope")["verdict"] == "refused"


def test_marketplace_install_requires_vetting_and_digest_match(tmp_path):
    source_root = tmp_path / "source"
    source_folder = _plugin(source_root)
    runtime = WasmPluginRuntime(tmp_path / "installed", sandbox_module=_fake_engine())
    preview = runtime.preview_plugin_directory(source_folder)
    entry = {
        "id": "com.example.echo", "version": "1.0.0",
        "origin_url": "https://marketplace.example/plugins/echo",
        "source_sha256": preview["source_sha256"], "capabilities": [],
    }
    bad_entry = {**entry, "source_sha256": "b" * 64}
    with pytest.raises(PluginValidationError, match="does not match the actual plugin package"):
        runtime.install_plugin_directory(source_folder, marketplace_entry=bad_entry)
    insecure_entry = {**entry, "origin_url": "http://marketplace.example/plugins/echo"}
    with pytest.raises(PluginValidationError, match="vetting"):
        runtime.install_plugin_directory(source_folder, marketplace_entry=insecure_entry)
    with pytest.raises(PluginValidationError, match="digest does not match"):
        runtime.install_plugin_directory(
            source_folder, expected_source_sha256="c" * 64, marketplace_entry=entry)
    installed = runtime.install_plugin_directory(
        source_folder, expected_source_sha256=preview["source_sha256"],
        marketplace_entry=entry)
    assert installed["source_sha256"] == preview["source_sha256"]


def test_local_discovery_finds_valid_and_reports_invalid_folders(tmp_path):
    source_root = tmp_path / "market"
    good = _plugin(source_root)
    another = _plugin(source_root, plugin_id="com.example.second")
    bad = source_root / "bad id folder"
    bad.mkdir()
    empty = source_root / "com.example.hollow"
    empty.mkdir()

    runtime = WasmPluginRuntime(tmp_path / "installed", sandbox_module=_fake_engine())
    out = runtime.discover_local_plugins([good, another, bad, empty])

    ids = sorted(item["id"] for item in out["discovered"])
    assert ids == ["com.example.echo", "com.example.second"]
    first = out["discovered"][0]
    assert first["status"] == "discovered_ready_for_preview"
    assert len(first["source_sha256"]) == 64
    reasons = " | ".join(item["reason"] for item in out["skipped"])
    assert "must match a valid plugin ID" in reasons
    assert len(out["skipped"]) == 2


def test_local_discovery_rejects_bad_input_and_dedupes(tmp_path):
    source_root = tmp_path / "market"
    good = _plugin(source_root)
    other_root = tmp_path / "market2"
    copy = _plugin(other_root)  # نفس معرف الحزمة في جذر بحث مختلف

    runtime = WasmPluginRuntime(tmp_path / "installed", sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError, match="must be a list"):
        runtime.discover_local_plugins("not-a-list")
    with pytest.raises(PluginValidationError, match="must be a list"):
        runtime.discover_local_plugins([str(good)] * 201)

    out = runtime.discover_local_plugins([good, copy])
    assert len(out["discovered"]) == 1  # نفس المعرف مرتين = واحد + تخطي
    assert any("duplicate" in item["reason"] for item in out["skipped"])
