"""التحكم في الكمبيوتر من الموبايل: قائمة مسموحة، تأكيد مرحلتين للخطير، مقفول افتراضيًا، وعبر HTTP حقيقي."""
import json
import urllib.error
import urllib.request

import pytest

import loky_link as L
from agents.computer_control_facade import ControlLock  # noqa: E402
from loky_pc_remote import ALL_ACTIONS, DANGEROUS_ACTIONS, PcRemote


class FakeApi:
    def __init__(self):
        self.calls = []

    def lock(self):
        self.calls.append(("lock",))

    def key(self, name, times=1):
        self.calls.append(("key", name, times))

    def launch_app(self, name):
        self.calls.append(("app", name))
        return True, f"تم فتح {name}"

    def open_url(self, url):
        self.calls.append(("url", url))

    def screenshot(self):
        return b"\xff\xd8fakejpeg"

    def power(self, kind):
        self.calls.append(("power", kind))

    def cancel_power(self):
        self.calls.append(("cancel",))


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


def make():
    t = [100.0]
    api = FakeApi()
    return PcRemote(api, clock=lambda: t[0]), api, t



def test_mobile_pc_mutating_action_uses_shared_control_lock(tmp_path):
    lock = ControlLock()
    observed = {}

    def pc_handler(action, arg="", confirm_token="", data=None):
        observed["action"] = action
        observed["owner"] = lock.info()["owner"]
        return {"ok": True}

    manager = L.LinkManager(
        tmp_path, {"pc": pc_handler}, port=0, host="127.0.0.1",
        control_lock=lock,
    )
    manager.set_pc_control(True)
    device = {"id": "phone", "scopes": ["pc:control"]}

    result = manager.pc_action({"action": "lock"}, device)

    assert result["ok"] is True
    assert observed["action"] == "lock"
    assert observed["owner"].startswith("pc-remote-")
    assert lock.info()["owner"] is None


def test_mobile_pc_action_fails_closed_when_shared_control_lock_is_busy(tmp_path):
    lock = ControlLock()
    lock.acquire("visual-agent", timeout=1.0, ttl=5.0)
    calls = []

    def pc_handler(action, arg="", confirm_token="", data=None):
        calls.append(action)
        return {"ok": True}

    manager = L.LinkManager(
        tmp_path, {"pc": pc_handler}, port=0, host="127.0.0.1",
        control_lock=lock,
    )
    manager.set_pc_control(True)
    manager._control_lock_timeout = 0.01
    device = {"id": "phone", "scopes": ["pc:control"]}

    result = manager.pc_action({"action": "lock"}, device)

    assert result["ok"] is False
    assert "مهمة تحكم تانية" in result["message"]
    assert calls == []
    assert lock.info()["owner"] == "visual-agent"
    lock.release("visual-agent")

def test_safe_actions_run_immediately():
    pc, api, _ = make()
    assert pc.run("lock")["ok"]
    assert pc.run("volume_up")["ok"] and api.calls[-1] == ("key", "volume_up", 5)
    pc.run("volume_down", "20")
    assert api.calls[-1] == ("key", "volume_down", 10)
    assert pc.run("open_app", "كروم")["ok"] and api.calls[-1] == ("app", "كروم")
    r = pc.run("screenshot")
    assert r["ok"] and r["mime"] == "image/jpeg" and r["image"]


def test_dangerous_needs_two_step_confirm_and_token_is_single_use():
    pc, api, _ = make()
    first = pc.run("shutdown")
    assert first["needs_confirm"] and not first["ok"] and not api.calls
    done = pc.run("shutdown", confirm_token=first["token"])
    assert done["ok"] and api.calls == [("power", "shutdown")]
    again = pc.run("shutdown", confirm_token=first["token"])
    assert again["needs_confirm"] and len(api.calls) == 1


def test_confirm_token_is_bound_to_action_and_expires():
    pc, api, t = make()
    tok = pc.run("shutdown")["token"]
    assert pc.run("restart", confirm_token=tok)["needs_confirm"]
    tok2 = pc.run("sleep")["token"]
    t[0] += 31
    assert pc.run("sleep", confirm_token=tok2)["needs_confirm"]
    assert not api.calls


def test_rejects_unknown_actions_and_bad_urls():
    pc, api, _ = make()
    for bad in ["format_disk", "cmd", "", "powershell"]:
        with pytest.raises(ValueError):
            pc.run(bad)
    with pytest.raises(ValueError):
        pc.run("open_url", "https://")
    assert pc.run("open_url", "example.com")["ok"] and api.calls[-1] == ("url", "https://example.com")
    assert not any(c[0] == "power" for c in api.calls)
    assert DANGEROUS_ACTIONS < ALL_ACTIONS and "cmd" not in ALL_ACTIONS


def test_os_error_is_reported_not_raised():
    pc, api, _ = make()
    def boom():
        raise RuntimeError("مش مدعوم")
    api.lock = boom
    r = pc.run("lock")
    assert not r["ok"] and "مش مدعوم" in r["message"]


def call(base, method, path, body=None, token=None):
    req = urllib.request.Request(base + path, method=method, data=None if body is None else json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


@pytest.fixture
def env(tmp_path):
    pc, api, _ = make()
    mgr = L.LinkManager(tmp_path, {"chat": lambda t, h: "ok", "facts": lambda: [], "add_fact": lambda f: "", "delete_fact": lambda k: "", "pc": pc.run},
                        port=0, host="127.0.0.1")
    mgr.start()
    info = mgr.new_pairing()
    s, d = call(f"http://127.0.0.1:{mgr.port}", "POST", "/v1/pair", {"code": info["code"], "device_name": "m"})
    yield mgr, api, f"http://127.0.0.1:{mgr.port}", d["token"]
    mgr.stop()


def test_disabled_by_default_then_enabled_by_pc_command(env):
    mgr, api, base, tok = env
    assert call(base, "GET", "/v1/pc/status", token=tok) == (
        200, {"enabled": False, "global_enabled": False, "device_allowed": False, "macs": []}
    )
    s, d = call(base, "POST", "/v1/pc", {"action": "lock"}, tok)
    assert s == 403 and "مقفول" in d["error"] and not api.calls
    reply, changed = mgr.handle_command("فعّل التحكم في الكمبيوتر من الموبايل")
    assert changed and "مفتاح التحكم العام" in reply
    s, d = call(base, "POST", "/v1/pc", {"action": "lock"}, tok)
    assert s == 403 and "صلاحية" in d["error"] and not api.calls
    reply, changed = mgr.handle_command("فعّل صلاحية التحكم للموبايل m")
    assert changed and "فعّلت صلاحية التحكم" in reply
    s, d = call(base, "POST", "/v1/pc", {"action": "lock"}, tok)
    assert s == 200 and d["ok"] and api.calls == [("lock",)]
    mgr.handle_command("وقف التحكم في الكمبيوتر من الموبايل")
    assert call(base, "POST", "/v1/pc", {"action": "lock"}, tok)[0] == 403


def test_requires_pairing_and_validates(env):
    mgr, api, base, tok = env
    mgr.set_pc_control(True)
    assert call(base, "POST", "/v1/pc", {"action": "lock"})[0] == 401
    assert call(base, "POST", "/v1/pc", {"action": "lock"}, tok)[0] == 403
    mgr.set_device_scope("m", "pc:control", True)
    assert call(base, "POST", "/v1/pc", {"action": "format_c"}, tok)[0] == 400
    s, d = call(base, "POST", "/v1/pc", {"action": "restart"}, tok)
    assert s == 200 and d["needs_confirm"] and not api.calls


def test_setting_persists(tmp_path):
    m = L.LinkManager(tmp_path, {"chat": lambda *a: ""}, port=0, host="127.0.0.1")
    m.set_pc_control(True)
    assert L.LinkManager(tmp_path, {"chat": lambda *a: ""}, port=0, host="127.0.0.1").pc_control is True


def test_pairing_assigns_minimum_scopes_and_never_grants_pc_control(env):
    mgr, api, base, tok = env
    status, permissions = call(base, "GET", "/v1/device/permissions", token=tok)
    assert status == 200
    assert permissions["scopes"] == ["chat", "history", "memory:read", "memory:write"]
    assert "pc:control" not in permissions["scopes"]
    listed = mgr.devices()
    assert listed[0]["scopes"] == permissions["scopes"]
    assert "token_hash" not in listed[0]


def test_memory_permissions_are_independent_per_device(env):
    mgr, api, base, tok = env
    assert call(base, "GET", "/v1/memory", token=tok)[0] == 200
    mgr.set_device_scope("m", "memory:read", False)
    assert call(base, "GET", "/v1/memory", token=tok)[0] == 403
    assert call(base, "POST", "/v1/memory", {"fact": "اختبار"}, tok)[0] == 200
    mgr.set_device_scope("m", "memory:write", False)
    assert call(base, "POST", "/v1/memory", {"fact": "اختبار"}, tok)[0] == 403
    assert call(base, "POST", "/v1/memory/delete", {"keyword": "اختبار"}, tok)[0] == 403


def test_pc_control_is_per_device_even_when_global_switch_is_enabled(tmp_path):
    pc, api, _ = make()
    mgr = L.LinkManager(
        tmp_path,
        {"chat": lambda t, h: "ok", "facts": lambda: [], "add_fact": lambda f: "", "delete_fact": lambda k: "", "pc": pc.run},
        port=0, host="127.0.0.1",
    )
    mgr.start()
    mgr.set_pc_control(True)
    tokens = []
    for name in ("phone-a", "phone-b"):
        info = mgr.new_pairing()
        status, payload = call(f"http://127.0.0.1:{mgr.port}", "POST", "/v1/pair", {"code": info["code"], "device_name": name})
        assert status == 200
        tokens.append(payload["token"])
    base = f"http://127.0.0.1:{mgr.port}"
    mgr.set_device_scope("phone-a", "pc:control", True)
    assert call(base, "POST", "/v1/pc", {"action": "lock"}, tokens[0])[0] == 200
    assert call(base, "POST", "/v1/pc", {"action": "lock"}, tokens[1])[0] == 403
    mgr.stop()


def test_legacy_device_scope_migration_keeps_safe_features_but_not_pc(tmp_path):
    mgr = L.LinkManager(tmp_path, {"chat": lambda *a: "ok"}, port=0, host="127.0.0.1")
    token = "legacy-device-token"
    device = {
        "id": "legacy01",
        "name": "legacy",
        "token_hash": L._hash(token),
        "created": "2026-01-01T00:00:00",
        "last_seen": "2026-01-01T00:00:00",
    }
    mgr._save_devices([device])
    migrated = mgr.auth(token)
    assert migrated["scopes"] == sorted(L.DEFAULT_DEVICE_SCOPES)
    assert "pc:control" not in migrated["scopes"]


def test_duplicate_device_names_require_id_for_scope_changes(tmp_path):
    mgr = L.LinkManager(tmp_path, {}, port=0, host="127.0.0.1")
    base = {"name": "same", "token_hash": "x", "created": "t", "last_seen": "t", "scopes": sorted(L.DEFAULT_DEVICE_SCOPES)}
    mgr._save_devices([{**base, "id": "a"}, {**base, "id": "b"}])
    with pytest.raises(ValueError, match="مكرر"):
        mgr.set_device_scope("same", "pc:control", True)
    assert mgr.set_device_scope("a", "pc:control", True)["id"] == "a"


def test_pc_action_requires_device_identity_even_when_global_switch_is_on(tmp_path):
    mgr = L.LinkManager(tmp_path, {"pc": lambda *a, **k: {"ok": True}}, port=0, host="127.0.0.1")
    mgr.set_pc_control(True)
    with pytest.raises(PermissionError, match="هوية الجهاز"):
        mgr.pc_action({"action": "lock"}, device=None)


def test_owner_can_revoke_per_device_pc_scope_with_command(env):
    mgr, api, base, tok = env
    mgr.set_pc_control(True)
    mgr.set_device_scope("m", "pc:control", True)
    assert call(base, "POST", "/v1/pc", {"action": "lock"}, tok)[0] == 200
    reply, changed = mgr.handle_command("وقف صلاحية التحكم للموبايل m")
    assert changed and "أوقفت صلاحية التحكم" in reply
    assert call(base, "POST", "/v1/pc", {"action": "lock"}, tok)[0] == 403
