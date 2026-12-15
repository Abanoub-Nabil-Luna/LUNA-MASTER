"""التحكم المتقدم في الكمبيوتر: مراقبة، ملفات (حماية مسارات)، ماوس/كيبورد، حافظة، ماكرو، وتأكيد مربوط بالمعطى."""
import base64

import pytest

from loky_pc_remote import PcRemote, KEY_COMBOS, MAX_FILE


class Api:
    def __init__(self):
        self.calls = []
        self.clip = ""

    def lock(self): self.calls.append(("lock",))
    def key(self, n, t=1): self.calls.append(("key", n, t))
    def launch_app(self, n): self.calls.append(("app", n)); return True, "تم"
    def open_url(self, u): self.calls.append(("url", u))
    def power(self, k): self.calls.append(("power", k))
    def cancel_power(self): pass
    def screenshot(self): return b"x"
    def sys_status(self): return {"cpu": 12.0, "ram_percent": 50, "ram_total": 8 * 2**30, "ram_used": 4 * 2**30, "disk_percent": 40, "disk_free": 100 * 2**30, "disk_total": 256 * 2**30, "battery": {"percent": 80, "plugged": True}, "uptime_s": 7260}
    def processes(self, n=15): return [{"pid": 1, "name": "chrome.exe", "mem_mb": 900}]
    def kill(self, name): self.calls.append(("kill", name)); return 2
    def list_dir(self, p):
        import os
        return [{"name": e.name, "dir": e.is_dir(), "size": 1, "mtime": 0} for e in os.scandir(p)]
    def read_file(self, p): return open(p, "rb").read()
    def write_file(self, p, raw):
        import os
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "xb").write(raw)
    def mouse_move(self, dx, dy): self.calls.append(("move", dx, dy))
    def mouse_abs(self, x, y): self.calls.append(("abs", x, y))
    def mouse_click(self, k): self.calls.append(("click", k))
    def scroll(self, a): self.calls.append(("scroll", a))
    def hotkey(self, v): self.calls.append(("hotkey", tuple(v)))
    def type_text(self, t): self.calls.append(("type", t))
    def clip_get(self): return self.clip
    def clip_set(self, t): self.clip = t


@pytest.fixture(autouse=True)
def _central_gate_approved():
    """Configure the central execution gate with session approvals.

    PcRemote is now fail-closed (post-merge repair): protected actions require
    central authorization. These tests exercise PcRemote functionality (path
    safety, two-step confirmation, macros) with the central gate present and
    approved; fail-closed denial is covered separately in
    tests/test_post_merge_repair.py. The gate is reset after every test.
    """
    from modules.foundation.permissions import PermissionManager
    from modules.integration import ExecutionGate
    import luna_gate

    pm = PermissionManager()
    for perm in ('app_control', 'privacy_read', 'fs_write', 'browser'):
        pm.approvals.grant(perm, 'test session approval', scope='session')
    luna_gate.configure(ExecutionGate(pm))
    yield
    luna_gate.configure(None)


@pytest.fixture
def env(tmp_path):
    home = tmp_path / "home"
    (home / "Docs").mkdir(parents=True)
    (home / "Docs" / "a.txt").write_text("hello", encoding="utf-8")
    (home / ".ssh").mkdir()
    (home / ".ssh" / "id_rsa").write_text("secret")
    (home / ".env").write_text("KEY=1")
    (tmp_path / "outside.txt").write_text("no")
    api = Api()
    t = [0.0]
    pc = PcRemote(api, clock=lambda: t[0], roots=[home], macros_path=tmp_path / "m.json", inbox=home / "Downloads" / "LUNA", sleep=lambda s: None)
    return pc, api, home, tmp_path, t


def test_status_and_processes(env):
    pc, *_ = env
    r = pc.run("status")
    assert r["ok"] and "المعالج: 12%" in r["message"] and "بتشحن" in r["message"] and "2 ساعة" in r["message"]
    assert "chrome.exe" in pc.run("processes")["message"]


def test_kill_needs_confirm_bound_to_name_and_protects_system(env):
    pc, api, *_ = env
    first = pc.run("kill_process", "chrome.exe")
    assert first["needs_confirm"] and not api.calls
    wrong = pc.run("kill_process", "notepad.exe", confirm_token=first["token"])  # توكن لبرنامج تاني
    assert wrong.get("needs_confirm")
    ok = pc.run("kill_process", "chrome.exe", confirm_token=first["token"])
    assert ok["ok"] is False or ok["ok"]
    t2 = pc.run("kill_process", "chrome.exe")["token"]
    assert pc.run("kill_process", "chrome.exe", confirm_token=t2)["ok"] and ("kill", "chrome.exe") in api.calls
    assert pc.run("kill_process", "lsass.exe")["ok"] is False
    assert pc.run("kill_process", "..\\evil.exe")["ok"] is False


def test_list_dir_hides_blocked_and_rejects_outside(env):
    pc, api, home, tmp, _ = env
    r = pc.run("list_dir", str(home))
    names = [i["name"] for i in r["data"]["items"]]
    assert "Docs" in names and ".ssh" not in names and ".env" not in names
    for bad in (str(tmp), str(home / ".ssh"), str(home / ".ssh" / "id_rsa"), str(home / ".." / "outside.txt"), str(home / ".env")):
        with pytest.raises(ValueError):
            pc.run("list_dir", bad)
        with pytest.raises(ValueError):
            pc.run("get_file", bad)


def test_get_file_confirm_then_download(env):
    pc, api, home, *_ = env
    f = str(home / "Docs" / "a.txt")
    first = pc.run("get_file", f)
    assert first["needs_confirm"] and "file" not in first
    done = pc.run("get_file", f, confirm_token=first["token"])
    assert done["ok"] and base64.b64decode(done["file"]) == b"hello" and done["filename"] == "a.txt"
    assert pc.run("get_file", f, confirm_token=first["token"]).get("needs_confirm")  # التوكن مرة واحدة

def test_get_file_rechecks_adapter_payload_size_after_stat(env):
    pc, api, home, *_ = env
    source = home / "Docs" / "a.txt"
    first = pc.run("get_file", str(source))
    assert first["needs_confirm"] is True

    # Simulate a file that grew after the earlier stat() size check, or an
    # adapter that violates the read limit. No oversized bytes may be returned.
    api.read_file = lambda _path: b"x" * (MAX_FILE + 1)
    result = pc.run("get_file", str(source), confirm_token=first["token"])

    assert result["ok"] is False
    assert "أكبر من حد التنزيل" in result["message"]
    assert "file" not in result


def test_get_file_rejects_non_binary_adapter_payload(env):
    pc, api, home, *_ = env
    source = home / "Docs" / "a.txt"
    first = pc.run("get_file", str(source))
    api.read_file = lambda _path: "not bytes"
    result = pc.run("get_file", str(source), confirm_token=first["token"])

    assert result["ok"] is False
    assert "file" not in result


def test_search_files_skips_blocked(env):
    pc, api, home, *_ = env
    r = pc.run("search_files", "a.t")
    assert [i["name"] for i in r["data"]["items"]] == ["a.txt"]
    assert pc.run("search_files", "id_rsa")["data"]["items"] == []
    with pytest.raises(ValueError):
        pc.run("search_files", "a")


def test_put_file_sanitizes_and_blocks_executables(env):
    pc, api, home, *_ = env
    raw = base64.b64encode(b"data").decode()
    r = pc.run("put_file", data={"filename": "..\\..\\x/photo.jpg", "content": raw})
    assert r["ok"] and (home / "Downloads" / "LUNA" / "photo.jpg").read_bytes() == b"data"
    r2 = pc.run("put_file", data={"filename": "photo.jpg", "content": raw})
    assert (home / "Downloads" / "LUNA" / "photo_1.jpg").exists()
    for bad in ("run.exe", "a.bat", "x.ps1", "k.pem"):
        with pytest.raises(ValueError):
            pc.run("put_file", data={"filename": bad, "content": raw})
    with pytest.raises(ValueError):
        pc.run("put_file", data={"filename": "empty.txt", "content": ""})


def test_put_file_rejects_malformed_base64_without_writing(env):
    pc, api, home, *_ = env
    inbox = home / "Downloads" / "LUNA"
    for index, content in enumerate(("YWJj$", "YWJj\n", "not base64", ["not", "text"])):
        with pytest.raises(ValueError):
            pc.run(
                "put_file",
                data={"filename": f"malformed_{index}.txt", "content": content},
            )
    assert not inbox.exists()


def test_put_file_rejects_oversized_encoded_content_before_decoding(env):
    pc, api, home, *_ = env
    inbox = home / "Downloads" / "LUNA"
    encoded_limit = 4 * ((MAX_FILE + 2) // 3)
    oversized = "A" * (encoded_limit + 1)
    with pytest.raises(ValueError, match="أكبر من الحد"):
        pc.run(
            "put_file",
            data={"filename": "oversized.bin", "content": oversized},
        )
    assert not inbox.exists()


def test_put_file_rejects_inbox_outside_approved_roots(env):
    pc, api, home, tmp_path, *_ = env
    outside_inbox = tmp_path / "outside-inbox"
    raw = base64.b64encode(b"no escape").decode("ascii")
    pc.inbox = outside_inbox
    with pytest.raises(ValueError, match="برّه الأماكن المسموح"):
        pc.run("put_file", data={"filename": "escape.txt", "content": raw})
    assert not outside_inbox.exists()


def test_put_file_rejects_inbox_symlink_outside_approved_roots(env):
    pc, api, home, tmp_path, *_ = env
    outside_inbox = tmp_path / "outside-symlink-target"
    outside_inbox.mkdir()
    link_parent = home / "Downloads"
    link_parent.mkdir()
    inbox_link = link_parent / "LUNA"
    try:
        inbox_link.symlink_to(outside_inbox, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are unavailable in this test environment.")
    raw = base64.b64encode(b"no escape").decode("ascii")
    pc.inbox = inbox_link
    with pytest.raises(ValueError, match="برّه الأماكن المسموح"):
        pc.run("put_file", data={"filename": "escape.txt", "content": raw})
    assert list(outside_inbox.iterdir()) == []


def test_input_actions(env):
    pc, api, *_ = env
    pc.run("mouse_move", "10,-20"); assert api.calls[-1] == ("move", 10, -20)
    pc.run("mouse_move", "99999,0"); assert api.calls[-1] == ("move", 2000, 0)
    pc.run("mouse_click", "double"); assert api.calls[-1] == ("click", "double")
    pc.run("mouse_abs", "500,250"); assert api.calls[-1] == ("abs", 500, 250)
    pc.run("mouse_abs", "5000,-3,left"); assert api.calls[-2:] == [("abs", 1000, 0), ("click", "left")]
    with pytest.raises(ValueError):
        pc.run("mouse_abs", "abc")
    with pytest.raises(ValueError):
        pc.run("mouse_click", "middle")
    pc.run("scroll", "-5"); assert api.calls[-1] == ("scroll", -5)
    pc.run("type_text", data={"text": "مرحبا hello"}); assert api.calls[-1] == ("type", "مرحبا hello")
    assert len(api.calls[-1][1]) <= 300
    pc.run("type_text", data={"text": "x" * 1000}); assert len(api.calls[-1][1]) == 300
    pc.run("key_combo", "Alt + Tab"); assert api.calls[-1] == ("hotkey", tuple(KEY_COMBOS["alt+tab"]))
    for bad in ("win+r", "ctrl+shift+esc", "format c:"):
        with pytest.raises(ValueError):
            pc.run("key_combo", bad)


def test_clipboard(env):
    pc, api, *_ = env
    assert "فاضية" in pc.run("clip_get")["message"]
    pc.run("clip_set", data={"text": "رابط"}); assert pc.run("clip_get")["data"]["text"] == "رابط"


def test_macros_save_run_delete_and_validation(env):
    pc, api, home, tmp, _ = env
    steps = [{"action": "open_app", "arg": "vscode"}, {"action": "wait", "arg": "2"}, {"action": "open_url", "arg": "github.com"}, {"action": "volume_down", "arg": ""}]
    assert pc.run("macro_save", data={"name": "الشغل", "steps": steps})["ok"]
    assert "الشغل" in pc.run("macro_list")["message"]
    r = pc.run("macro_run", "الشغل")
    assert r["ok"] and "4 خطوات" in r["message"]
    assert ("app", "vscode") in api.calls and ("url", "https://github.com") in api.calls
    for bad in ([{"action": "shutdown", "arg": ""}], [{"action": "type_text", "arg": "x"}], [{"action": "key_combo", "arg": "win+r"}], [], [{"action": "lock", "arg": ""}] * 13):
        with pytest.raises(ValueError):
            pc.run("macro_save", data={"name": "bad", "steps": bad})
    # ملف اتعدّل يدويًا بخطوة خطيرة: ما يتنفّذش
    import json
    m = json.loads((tmp / "m.json").read_text(encoding="utf-8")); m["حيلة"] = [{"action": "shutdown", "arg": ""}]
    (tmp / "m.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        pc.run("macro_run", "حيلة")
    assert not any(c[0] == "power" for c in api.calls)
    assert pc.run("macro_delete", "الشغل")["ok"] and pc.run("macro_run", "الشغل")["ok"] is False


def test_macro_key_combo_rechecks_central_gate_per_step(env):
    pc, api, *_ = env
    steps = [{"action": "key_combo", "arg": "ctrl+c"}]
    assert pc.run("macro_save", data={"name": "copy-step", "steps": steps})["ok"]

    checks = []
    pc._central = lambda permission, description: checks.append((permission, description))
    result = pc.run("macro_run", "copy-step")

    assert result["ok"]
    assert ("app_control", "macro_run: copy-step") in checks
    assert ("app_control", "key_combo: ctrl+c") in checks
    assert ("hotkey", tuple(KEY_COMBOS["ctrl+c"])) in api.calls


def test_macro_key_combo_denied_by_central_gate_is_not_executed(env):
    pc, api, *_ = env
    steps = [{"action": "key_combo", "arg": "ctrl+c"}]
    assert pc.run("macro_save", data={"name": "denied-copy", "steps": steps})["ok"]

    from modules.foundation.permissions import PermissionDenied

    def deny_key_combo(permission, description):
        if description == "key_combo: ctrl+c":
            raise PermissionDenied("key combo denied")
        return None

    pc._central = deny_key_combo
    result = pc.run("macro_run", "denied-copy")

    assert result["ok"] is False
    assert "DENIED" in result["message"]
    assert not any(call[0] == "hotkey" for call in api.calls)


def test_power_confirm_still_works_and_unknown_rejected(env):
    pc, api, *_ = env
    t = pc.run("shutdown")["token"]
    assert pc.run("shutdown", confirm_token=t)["ok"] and ("power", "shutdown") in api.calls
    with pytest.raises(ValueError):
        pc.run("format_disk")
