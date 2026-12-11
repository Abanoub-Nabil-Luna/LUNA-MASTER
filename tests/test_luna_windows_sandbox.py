from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from luna_windows_sandbox import LunaWindowsSandbox, WindowsSandboxError


def _sandbox(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    executable = tmp_path / "WindowsSandbox.exe"
    executable.write_bytes(b"fake test executable")
    state = tmp_path / "state"
    return project, LunaWindowsSandbox(
        project,
        state,
        windows=True,
        sandbox_executable=executable,
        home=tmp_path,
    )


def test_status_never_claims_available_off_windows(tmp_path):
    executable = tmp_path / "WindowsSandbox.exe"
    executable.write_bytes(b"stub")
    sandbox = LunaWindowsSandbox(
        tmp_path,
        tmp_path / "state",
        windows=False,
        sandbox_executable=executable,
        home=tmp_path,
    )
    status = sandbox.status()
    assert status["platform_supported"] is False
    assert status["available"] is False


def test_prepare_creates_sanitized_readonly_input_and_isolated_writable_output(tmp_path):
    project, sandbox = _sandbox(tmp_path)
    (project / "main.py").write_text("print('safe')", encoding="utf-8")
    (project / "README.md").write_text("# Demo", encoding="utf-8")
    (project / ".env").write_text("API_KEY=must_not_copy", encoding="utf-8")
    (project / ".env.local").write_text("SECRET=must_not_copy", encoding="utf-8")
    (project / "credentials.json").write_text('{"token":"must_not_copy"}', encoding="utf-8")
    (project / "private_secret.txt").write_text("must_not_copy", encoding="utf-8")
    (project / "memory.json").write_text('{"fact":"private"}', encoding="utf-8")
    (project / ".git").mkdir()
    (project / ".git" / "config").write_text("[remote]", encoding="utf-8")
    (project / ".venv").mkdir()
    (project / ".venv" / "private.py").write_text("private", encoding="utf-8")

    result = sandbox.prepare(project)

    input_dir = Path(result["input_snapshot"])
    output_dir = Path(result["output_folder"])
    config_path = Path(result["config"])
    assert result["launched"] is False
    assert result["files_copied"] == 2
    assert result["files_skipped"] >= 4
    assert (input_dir / "main.py").is_file()
    assert (input_dir / "README.md").is_file()
    assert not (input_dir / ".env").exists()
    assert not (input_dir / "credentials.json").exists()
    assert not (input_dir / "private_secret.txt").exists()
    assert not (input_dir / "memory.json").exists()
    assert not (input_dir / ".git").exists()
    assert not (input_dir / ".venv").exists()
    assert output_dir.is_dir()
    assert list(output_dir.iterdir()) == []

    root = ET.parse(config_path).getroot()
    settings = {child.tag: child for child in root}
    assert settings["Networking"].text == "Disable"
    assert settings["VGpu"].text == "Disable"
    assert settings["ClipboardRedirection"].text == "Disable"
    assert settings["AudioInput"].text == "Disable"
    assert settings["VideoInput"].text == "Disable"
    assert settings["PrinterRedirection"].text == "Disable"
    assert settings["ProtectedClient"].text == "Enable"
    mappings = settings["MappedFolders"].findall("MappedFolder")
    assert len(mappings) == 2
    assert mappings[0].findtext("HostFolder") == str(input_dir)
    assert mappings[0].findtext("ReadOnly") == "true"
    assert mappings[1].findtext("HostFolder") == str(output_dir)
    assert mappings[1].findtext("ReadOnly") == "false"
    assert not settings.get("LogonCommand")


def test_prepare_rejects_workspace_outside_allowed_roots(tmp_path):
    project, sandbox = _sandbox(tmp_path)
    outside = tmp_path.parent / "outside-sandbox-test"
    outside.mkdir()
    with pytest.raises(WindowsSandboxError, match="للحماية"):
        sandbox.prepare(outside)


def test_prepare_rejects_a_symlinked_workspace_root(tmp_path):
    project, sandbox = _sandbox(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "linked-project"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this environment.")
    with pytest.raises(WindowsSandboxError, match="روابط المجلدات الرمزية"):
        sandbox.prepare(link)


def test_prepare_rejects_symlink_root_and_skips_nested_symlinks(tmp_path):
    project, sandbox = _sandbox(tmp_path)
    (project / "regular.py").write_text("print(1)", encoding="utf-8")
    external = tmp_path / "external.txt"
    external.write_text("do not copy", encoding="utf-8")
    linked = project / "linked.txt"
    try:
        linked.symlink_to(external)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this environment.")

    result = sandbox.prepare(project)
    assert (Path(result["input_snapshot"]) / "regular.py").is_file()
    assert not (Path(result["input_snapshot"]) / "linked.txt").exists()


def test_prepare_requires_windows_sandbox_binary_and_does_not_launch(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    sandbox = LunaWindowsSandbox(
        project,
        tmp_path / "state",
        windows=True,
        sandbox_executable=tmp_path / "missing.exe",
        home=tmp_path,
    )
    with pytest.raises(WindowsSandboxError, match="WindowsSandbox.exe"):
        sandbox.prepare(project)


def test_prepare_cleans_up_incomplete_session_on_copy_failure(tmp_path, monkeypatch):
    project, sandbox = _sandbox(tmp_path)
    (project / "main.py").write_text("print(1)", encoding="utf-8")

    def fail_copy(*_args, **_kwargs):
        raise WindowsSandboxError("test copy failure")

    monkeypatch.setattr(sandbox, "_copy_workspace", fail_copy)
    with pytest.raises(WindowsSandboxError, match="test copy failure"):
        sandbox.prepare(project)
    assert not sandbox.state_root.exists() or list(sandbox.state_root.iterdir()) == []


def test_prepare_rejects_workspace_size_over_limit(tmp_path):
    project, sandbox = _sandbox(tmp_path)
    huge = project / "huge.bin"
    huge.write_bytes(b"x" * (sandbox.MAX_FILE_BYTES + 1))
    with pytest.raises(WindowsSandboxError, match="لم يتم العثور"):
        sandbox.prepare(project)



def test_prepare_persists_manifest_and_can_be_loaded_after_restart(tmp_path):
    project, sandbox = _sandbox(tmp_path)
    (project / "main.py").write_text("print(1)", encoding="utf-8")

    prepared = sandbox.prepare(project)
    restored = LunaWindowsSandbox(
        project,
        sandbox.state_root,
        windows=True,
        sandbox_executable=sandbox.sandbox_executable,
        home=tmp_path,
    )
    loaded = restored.get_session(prepared["session_id"])
    assert loaded["session_id"] == prepared["session_id"]
    assert Path(loaded["input_snapshot"]).is_dir()
    assert Path(loaded["output_folder"]).is_dir()
    assert Path(loaded["config"]).is_file()
    assert loaded["launch_requested"] is False


def test_launch_opens_only_validated_generated_wsb_file_once(tmp_path, monkeypatch):
    import luna_windows_sandbox as sandbox_module

    project, sandbox = _sandbox(tmp_path)
    (project / "main.py").write_text("print(1)", encoding="utf-8")
    prepared = sandbox.prepare(project)
    opened = []
    monkeypatch.setattr(
        sandbox_module.os, "startfile",
        lambda value: opened.append(str(value)),
        raising=False,
    )

    result = sandbox.launch(prepared["session_id"])
    assert opened == [prepared["config"]]
    assert result["launch_requested"] is True
    assert result["session_id"] == prepared["session_id"]
    assert "launcher_pid" not in result
    assert "لا يؤكد" in result["note"]
    saved = sandbox.get_session(prepared["session_id"])
    assert saved["launch_requested"] is True
    assert saved["launched"] is False
    with pytest.raises(WindowsSandboxError, match="بالفعل"):
        sandbox.launch(prepared["session_id"])
    assert len(opened) == 1


@pytest.mark.parametrize(
    ("mutate", "expected_message"),
    [
        ("network", "تعطيل الاتصالات"),
        ("writable_input", "المجلدات المربوطة"),
        ("logon", "عناصر غير معتمدة"),
        ("extra_mapping", "عناصر غير معتمدة أو مكررة"),
    ],
)
def test_launch_rejects_modified_or_unapproved_wsb_configuration(
    tmp_path, monkeypatch, mutate, expected_message
):
    import luna_windows_sandbox as sandbox_module

    project, sandbox = _sandbox(tmp_path)
    (project / "main.py").write_text("print(1)", encoding="utf-8")
    prepared = sandbox.prepare(project)
    config = Path(prepared["config"])
    root = ET.parse(config).getroot()
    settings = {child.tag: child for child in root}
    if mutate == "network":
        settings["Networking"].text = "Enable"
    elif mutate == "writable_input":
        first = settings["MappedFolders"].findall("MappedFolder")[0]
        first.find("ReadOnly").text = "false"
    elif mutate == "logon":
        ET.SubElement(root, "LogonCommand")
    elif mutate == "extra_mapping":
        ET.SubElement(settings["MappedFolders"], "MappedFolder")
    config.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
    opened = []
    monkeypatch.setattr(
        sandbox_module.os, "startfile",
        lambda value: opened.append(str(value)),
        raising=False,
    )

    with pytest.raises(WindowsSandboxError, match=expected_message):
        sandbox.launch(prepared["session_id"])
    assert opened == []
    assert sandbox.get_session(prepared["session_id"])["launch_requested"] is False


def test_launch_rejects_foreign_session_ids_and_corrupt_manifests(tmp_path, monkeypatch):
    import json
    import luna_windows_sandbox as sandbox_module

    project, sandbox = _sandbox(tmp_path)
    (project / "main.py").write_text("print(1)", encoding="utf-8")
    prepared = sandbox.prepare(project)
    opened = []
    monkeypatch.setattr(
        sandbox_module.os, "startfile",
        lambda value: opened.append(str(value)),
        raising=False,
    )
    with pytest.raises(WindowsSandboxError):
        sandbox.launch("../outside")

    manifest_path = Path(prepared["config"]).parent / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["config"] = str(tmp_path / "foreign.wsb")
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(WindowsSandboxError):
        sandbox.launch(prepared["session_id"])
    assert opened == []


def test_launch_requires_windows_feature_and_shell_association(tmp_path, monkeypatch):
    import luna_windows_sandbox as sandbox_module

    project, sandbox = _sandbox(tmp_path)
    (project / "main.py").write_text("print(1)", encoding="utf-8")
    prepared = sandbox.prepare(project)
    monkeypatch.delattr(sandbox_module.os, "startfile", raising=False)
    with pytest.raises(WindowsSandboxError, match="Shell"):
        sandbox.launch(prepared["session_id"])
    assert sandbox.get_session(prepared["session_id"])["launch_requested"] is False
