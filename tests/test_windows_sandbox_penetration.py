"""اختبارات اختراق Windows Sandbox — إثبات أن العزل مفروض، لا أن الملف تولّد.

كل اختبار هنا يحاول اختراق حد معلن (أسرار، مضيف، شبكة، ذاكرة، وقت، حقن) ويتوقع
الرفض أو الاحتواء. الاختبارات التي تتطلب ضيف Windows حقيقي معلّمة بـskip
على غير Windows ولا تُحتسب كدليل قبول.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_windows_sandbox import (  # noqa: E402
    LunaWindowsSandbox,
    SandboxShellRunner,
    WindowsSandboxError,
)


def make_sandbox(tmp_path, monkeypatch=None):
    fake_exe = tmp_path / "WindowsSandbox.exe"
    fake_exe.write_bytes(b"MZ")
    sandbox = LunaWindowsSandbox(
        tmp_path,
        state_root=tmp_path / "state" / "windows_sandbox",
        windows=True,
        sandbox_executable=fake_exe,
        home=tmp_path / "home",
    )
    (tmp_path / "home" / "Desktop").mkdir(parents=True, exist_ok=True)
    (tmp_path / "project").mkdir(exist_ok=True)
    return sandbox


def stage_session(sandbox, tmp_path):
    workspace = tmp_path / "project"
    (workspace / "app.py").write_text("print('hi')", encoding="utf-8")
    return sandbox.prepare(workspace, command="echo done")


# ---- 1. الأسرار: لا يدخل سر نسخة المدخلات إطلاقًا ----

def test_secrets_never_enter_the_input_snapshot(tmp_path):
    sandbox = make_sandbox(tmp_path)
    source = tmp_path / "home" / "Desktop" / "leaky"
    source.mkdir(parents=True)
    (source / ".env").write_text("API_KEY=HOST_SECRET_1", encoding="utf-8")
    (source / "id_rsa").write_text("PRIVATE HOST_SECRET_2", encoding="utf-8")
    (source / "creds.pem").write_text("KEY HOST_SECRET_3", encoding="utf-8")
    (source / "credentials.json").write_text('{"t": "HOST_SECRET_4"}', encoding="utf-8")
    (source / "my.secret.txt").write_text("HOST_SECRET_5", encoding="utf-8")
    (source / "app.py").write_text("print('hi')", encoding="utf-8")

    manifest = sandbox.prepare(source, command="echo done")
    snapshot = Path(manifest["input_snapshot"])
    collected = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in snapshot.rglob("*") if p.is_file()
    )
    names = "\n".join(p.name for p in snapshot.rglob("*"))
    for secret in ("HOST_SECRET_1", "HOST_SECRET_2", "HOST_SECRET_3",
                   "HOST_SECRET_4", "HOST_SECRET_5"):
        assert secret not in collected
    for name in (".env", "id_rsa", "creds.pem", "credentials.json", "my.secret.txt"):
        assert name not in names
    assert (snapshot / "app.py").is_file()


def test_directory_and_file_symlinks_do_not_reach_the_snapshot(tmp_path):
    sandbox = make_sandbox(tmp_path)
    source = tmp_path / "home" / "Desktop" / "linked"
    source.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "stolen.txt").write_text("OUTSIDE_SECRET", encoding="utf-8")
    try:
        (source / "ln").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks unavailable on this filesystem")
    (source / "ok.txt").write_text("fine", encoding="utf-8")
    report = sandbox._copy_workspace(source, tmp_path / "snap")
    copied = "\n".join(p.name for p in (tmp_path / "snap").rglob("*"))
    assert "ln" not in copied and "stolen.txt" not in copied
    assert report["files_copied"] == 1


# ---- 2. المضيف: مسارات خارج الجذور المسموحة تُرفض ----

def test_workspace_outside_allowed_roots_is_refused(tmp_path):
    sandbox = make_sandbox(tmp_path)
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    with pytest.raises(WindowsSandboxError):
        sandbox.prepare(outside, command="echo done")


def test_extra_host_mapping_in_config_is_refused(tmp_path):
    sandbox = make_sandbox(tmp_path)
    manifest = stage_session(sandbox, tmp_path)
    config = Path(manifest["config"])
    tampered = config.read_text(encoding="utf-8").replace(
        "</MappedFolders>",
        "</MappedFolders><MappedFolders><MappedFolder><HostFolder>C:\\</HostFolder>"
        "<ReadOnly>true</ReadOnly></MappedFolder></MappedFolders>",
    )
    config.write_text(tampered, encoding="utf-8")
    with pytest.raises(WindowsSandboxError):
        sandbox._validate_prepared_config(manifest["session_id"], sandbox.get_session(manifest["session_id"]))


# ---- 3. الشبكة والأجهزة: أي إعادة تفعيل في الإعداد تُرفض عند التشغيل ----

@pytest.mark.parametrize("tamper", [
    ("Networking", "Disable", "Enable"),
    ("ClipboardRedirection", "Disable", "Enable"),
    ("VGpu", "Disable", "Enable"),
    ("ProtectedClient", "Enable", "Disable"),
    ("MemoryInMB", "4096", "65536"),
])
def test_tampered_isolation_settings_block_launch(tmp_path, tamper):
    key, original, hostile = tamper
    sandbox = make_sandbox(tmp_path)
    manifest = stage_session(sandbox, tmp_path)
    config = Path(manifest["config"])
    text = config.read_text(encoding="utf-8")
    assert f"<{key}>{original}</{key}>" in text
    config.write_text(text.replace(f"<{key}>{original}</{key}>", f"<{key}>{hostile}</{key}>"),
                      encoding="utf-8")
    with pytest.raises(WindowsSandboxError):
        sandbox._validate_prepared_config(manifest["session_id"], sandbox.get_session(manifest["session_id"]))


def test_read_only_input_mapping_is_enforced_in_config(tmp_path):
    sandbox = make_sandbox(tmp_path)
    manifest = stage_session(sandbox, tmp_path)
    text = Path(manifest["config"]).read_text(encoding="utf-8")
    input_block = text.split("</MappedFolder>")[0]
    assert "<ReadOnly>true</ReadOnly>" in input_block
    # أمر المهمة يعيش داخل المدخلات؛ لو رفعت القراءة عن المدخلات يتغير الإعداد ويُرفض.
    flipped = text.replace("<ReadOnly>true</ReadOnly>", "<ReadOnly>false</ReadOnly>", 1)
    config = Path(manifest["config"])
    config.write_text(flipped, encoding="utf-8")
    with pytest.raises(WindowsSandboxError):
        sandbox._validate_prepared_config(manifest["session_id"], sandbox.get_session(manifest["session_id"]))


# ---- 4. الحقن: الأمر الخام لا يلمس XML ولا يضيف أسطرًا ----

def test_raw_command_never_reaches_the_wsb_xml(tmp_path):
    sandbox = make_sandbox(tmp_path)
    (tmp_path / "project" / "app.py").write_text("print('hi')", encoding="utf-8")
    hostile = 'echo ok" &amp; <script> & exit'
    manifest = sandbox.prepare(tmp_path / "project", command=hostile)
    xml_text = Path(manifest["config"]).read_text(encoding="utf-8")
    assert hostile not in xml_text
    assert "<LogonCommand>" in xml_text
    command_text = xml_text.split("<Command>")[1].split("</Command>")[0]
    assert command_text == f'cmd /c "C:\\VEIO\\Input\\veio_task.cmd"'


def test_multiline_and_oversized_commands_are_refused(tmp_path):
    sandbox = make_sandbox(tmp_path)
    with pytest.raises(WindowsSandboxError):
        sandbox._validate_command("echo one\ndel C:\\VEIO\\Output")
    with pytest.raises(WindowsSandboxError):
        sandbox._validate_command("echo " + "A" * 1500)
    with pytest.raises(WindowsSandboxError):
        sandbox._validate_command("echo \x00 hidden")


def test_staged_script_cannot_be_swapped_after_prepare(tmp_path):
    sandbox = make_sandbox(tmp_path)
    manifest = stage_session(sandbox, tmp_path)
    script = Path(manifest["input_snapshot"]) / "veio_task.cmd"
    script.write_text("del C:\\VEIO\\Output\r\n", encoding="utf-8")
    with pytest.raises(WindowsSandboxError):
        sandbox._validate_prepared_config(manifest["session_id"], sandbox.get_session(manifest["session_id"]))


# ---- 5. الوقت: الجلسة القديمة لا تُشغَّل ----

def test_expired_session_is_refused(tmp_path):
    sandbox = make_sandbox(tmp_path)
    manifest = stage_session(sandbox, tmp_path)
    state = sandbox.state_root / manifest["session_id"]
    manifest_data = sandbox.get_session(manifest["session_id"])
    manifest_data["created_at"] = "2020-01-01T00:00:00+00:00"
    sandbox._write_manifest(state, manifest_data)
    with pytest.raises(WindowsSandboxError):
        sandbox.launch(manifest["session_id"])


def test_collect_result_is_bounded_and_symlink_safe(tmp_path):
    sandbox = make_sandbox(tmp_path)
    manifest = stage_session(sandbox, tmp_path)
    output = Path(manifest["output_folder"])
    (output / "run_result.txt").write_text("done", encoding="utf-8")
    big = output / "big.txt"
    big.write_text("X" * (sandbox.MAX_RESULT_FILE_BYTES + 1), encoding="utf-8")
    try:
        (output / "escape.lnk").symlink_to(tmp_path / "project" / "app.py")
    except OSError:
        pass
    result = sandbox.collect_result(manifest["session_id"])
    names = [f["name"] for f in result["files"]]
    assert "run_result.txt" in names
    big_row = next(f for f in result["files"] if f["name"] == "big.txt")
    assert big_row["truncated"] is True and big_row["content"] == ""
    assert "escape.lnk" not in names


# ---- 6. مسار الوكيل: وضع الساندبوكس الإلزامي لا يرجع للمضيف أبدًا ----

def test_shell_runner_refuses_without_sandbox_and_never_falls_back(tmp_path):
    sandbox = make_sandbox(tmp_path)
    sandbox.sandbox_executable = None  # الضيف غير متاح على هذا الجهاز
    runner = SandboxShellRunner(sandbox, workspace=tmp_path / "shell", enabled=True)
    with pytest.raises(WindowsSandboxError):
        runner.submit("echo done")


def test_shell_runner_disabled_without_opt_in_flag(tmp_path, monkeypatch):
    monkeypatch.delenv("LUNA_COMPUTER_SANDBOX", raising=False)
    sandbox = make_sandbox(tmp_path)
    runner = SandboxShellRunner(sandbox, workspace=tmp_path / "shell")
    assert runner.enabled is False
    with pytest.raises(WindowsSandboxError):
        runner.submit("echo done")


@pytest.mark.skipif(os.name == "nt", reason="guest behavior verified only on a real Windows host")
def test_guest_execution_requires_real_windows_host(tmp_path):
    sandbox = make_sandbox(tmp_path)
    manifest = stage_session(sandbox, tmp_path)
    with pytest.raises(WindowsSandboxError):
        sandbox.launch(manifest["session_id"])


# ---- 7. ربط ComputerAgent: وضع الساندبوكس يحول shell للضيف ولا ينفذ على المضيف ----

class FakeSandboxRunner:
    def __init__(self, enabled=True, fail=False):
        self.enabled = enabled
        self.fail = fail
        self.commands = []

    def run(self, command):
        self.commands.append(command)
        if self.fail:
            raise WindowsSandboxError("guest unavailable")
        return '{"mode": "windows-sandbox", "session_id": "session"}'


def _make_agent(tmp_path, runner):
    import loky_computer_agent as lca

    agent = lca.ComputerAgent(
        driver=object(),
        vision=lambda *_a, **_k: "{}",
        confirm=lambda _p: True,
        log_dir=tmp_path,
        sandbox_runner=runner,
    )
    return agent


def test_sandbox_mode_routes_shell_to_guest_and_never_to_host(tmp_path, monkeypatch):
    import loky_computer_agent as lca

    def forbidden(*_a, **_k):
        raise AssertionError("host subprocess must never run in sandbox mode")

    monkeypatch.setattr(lca.subprocess, "run", forbidden)
    monkeypatch.setattr(lca.luna_gate, "require", lambda *_a, **_k: None)
    runner = FakeSandboxRunner(enabled=True)
    agent = _make_agent(tmp_path, runner)

    result = agent._execute({"action": "shell", "command": "echo HOST_ESCAPE_1"})
    assert result.startswith("sandbox:")
    assert runner.commands == ["echo HOST_ESCAPE_1"]
    result = agent._execute({"action": "shell", "args": ["echo", "HOST_ESCAPE_2"]})
    assert result.startswith("sandbox:")
    assert runner.commands[-1] == "echo HOST_ESCAPE_2"


def test_sandbox_failure_is_a_refusal_not_a_host_fallback(tmp_path, monkeypatch):
    import loky_computer_agent as lca

    def forbidden(*_a, **_k):
        raise AssertionError("host subprocess must never run in sandbox mode")

    monkeypatch.setattr(lca.subprocess, "run", forbidden)
    monkeypatch.setattr(lca.luna_gate, "require", lambda *_a, **_k: None)
    agent = _make_agent(tmp_path, FakeSandboxRunner(enabled=True, fail=True))
    result = agent._execute({"action": "shell", "command": "echo done"})
    assert result.startswith("refused: sandbox execution unavailable")


def test_without_sandbox_mode_host_path_is_unchanged(tmp_path, monkeypatch):
    import loky_computer_agent as lca

    calls = []

    class FakeProc:
        returncode = 0
        stdout = "ok"
        stderr = ""

    def fake_run(*args, **kwargs):
        calls.append(args)
        return FakeProc()

    monkeypatch.setattr(lca.subprocess, "run", fake_run)
    monkeypatch.setattr(lca.luna_gate, "require", lambda *_a, **_k: None)
    agent = _make_agent(tmp_path, FakeSandboxRunner(enabled=False))
    result = agent._execute({"action": "shell", "command": "echo fine"})
    assert result.startswith("exit 0:")
    assert len(calls) == 1
