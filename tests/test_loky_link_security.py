"""توقيع طلبات ربط الموبايل: التحقق، الإعادة، التدوير، والصلاحيات المقسّمة."""
import json
import secrets
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core", ROOT / "modules" / "core" / "integrations"):
    sys.path.insert(0, str(p))
import loky_link as L  # noqa: E402
import loky_link_security as S  # noqa: E402
import loky_pc_remote as P  # noqa: E402

_HANDLERS = {"chat": lambda *a, **k: "تمام",
             "add_fact": lambda text: "حفظتها",
             "facts": lambda: [],
             "delete_fact": lambda kw: "تم"}


def _pair(tmp_path, name="Pixel"):
    mgr = L.LinkManager(tmp_path, dict(_HANDLERS), port=0, host="127.0.0.1")
    info = mgr.new_pairing()
    token, device = mgr._pair_with(json.loads(info["payload"])["code"], name)
    return mgr, token, device


def _headers(key, key_id, method, path, body: bytes, seq, *, ts=None, sig=None):
    ts = str(int(ts if ts is not None else time.time()))
    nonce = secrets.token_hex(8)
    signature = sig if sig is not None else S.sign_request(key, method, path, ts, nonce, str(seq), body)
    return {"X-VEIO-Key-Id": key_id, "X-VEIO-Timestamp": ts, "X-VEIO-Nonce": nonce,
            "X-VEIO-Sequence": str(seq), "X-VEIO-Signature": signature}


def test_pc_action_scope_mapping_covers_all_actions():
    all_actions = (P.SAFE_ACTIONS | P.MONITOR_ACTIONS | P.FILE_ACTIONS | P.INPUT_ACTIONS
                   | P.CLIP_ACTIONS | P.MACRO_ACTIONS | P.CONFIRM_ACTIONS | P.DANGEROUS_ACTIONS)
    for action in all_actions - P.MONITOR_ACTIONS:
        assert S.required_pc_scope(action) in set(S.PC_SCOPES), action
    for action in P.MONITOR_ACTIONS:
        assert S.required_pc_scope(action) is None
    assert S.required_pc_scope("shutdown") == "pc:power"
    assert S.required_pc_scope("screenshot") == "pc:screen"
    assert S.required_pc_scope("get_file") == "pc:files"
    assert S.required_pc_scope("type_text") == "pc:input"
    assert S.required_pc_scope("") is None
    # النطاق الرئيسي يمنح كل الفئات، والجهاز بلا صلاحيات لا يملك شيئًا
    assert all(S.scope_categories({"pc:control"}).values())
    assert not any(S.scope_categories({"chat"}).values())
    assert S.scope_categories({"pc:files"}) == {"pc:files": True, "pc:input": False,
                                                "pc:power": False, "pc:screen": False}


def test_signature_roundtrip_replay_tamper_window():
    sec = S.LinkSecurity()
    kid, key = sec.issue_key()
    dev = {"id": "d1", "signing_key": key, "signing_key_id": kid}
    body = b'{"fact": "x"}'
    path, now = "/v1/memory", time.time()
    # حتمية التوقيع: نفس المدخلات = نفس التوقيع، وتغيير الجسم يغيّره
    h = _headers(key, kid, "POST", path, body, 1)
    assert h["X-VEIO-Signature"] == S.sign_request(key, "POST", path, h["X-VEIO-Timestamp"],
                                                   h["X-VEIO-Nonce"], "1", body)
    assert sec.verify_request(dev, method="POST", path=path, headers=h, body=body, now=now) == (True, None)
    # إعادة نفس الطلب حرفيًا: نونس مستخدم + تسلسل ثابت = مرفوض
    ok, why = sec.verify_request(dev, method="POST", path=path, headers=h, body=body, now=now)
    assert not ok and "مكرر" in (why or "")
    # توقيع سليم بتسلسل رجوعي = مرفوض
    h2 = _headers(key, kid, "POST", path, body, 1)
    ok, why = sec.verify_request(dev, method="POST", path=path, headers=h2, body=body, now=now)
    assert not ok and "التسلسل" in (why or "")
    # تسلسل متزايد = مقبول
    h3 = _headers(key, kid, "POST", path, body, 5)
    assert sec.verify_request(dev, method="POST", path=path, headers=h3, body=body, now=now) == (True, None)
    # جسم متلاعب به = توقيع غير صالح
    h4 = _headers(key, kid, "POST", path, body, 6)
    ok, why = sec.verify_request(dev, method="POST", path=path, headers=h4, body=b'{"fact": "y"}', now=now)
    assert not ok and "توقيع" in (why or "")
    # توقيع مزوَّر = مرفوض
    h5 = _headers(key, kid, "POST", path, body, 7, sig="0" * 64)
    ok, why = sec.verify_request(dev, method="POST", path=path, headers=h5, body=body, now=now)
    assert not ok and "توقيع" in (why or "")
    # خارج النافذة الزمنية = مرفوض
    h6 = _headers(key, kid, "POST", path, body, 8, ts=now - 10_000)
    ok, why = sec.verify_request(dev, method="POST", path=path, headers=h6, body=body, now=now)
    assert not ok and "الزمنية" in (why or "")
    # ترويسات ناقصة = مرفوض
    ok, why = sec.verify_request(dev, method="POST", path=path, headers={}, body=body, now=now)
    assert not ok and "ناقص" in (why or "")
    # معرّف مفتاح غريب بلا مفتاح سابق = مرفوض
    h7 = _headers(key, "k_other", "POST", path, body, 9)
    ok, why = sec.verify_request(dev, method="POST", path=path, headers=h7, body=body, now=now)
    assert not ok and "مطابق" in (why or "")
    # جهاز قديم بلا مفتاح: المصادقة الحالية تكفي
    assert S.LinkSecurity().verify_request({"id": "d2"}, method="GET", path="/v1/x",
                                           headers={}, body=b"", now=now) == (True, None)


def test_key_rotation_with_prev_grace(tmp_path):
    mgr, token, device = _pair(tmp_path)
    old_id, old_key = device["signing_key_id"], device["signing_key"]
    rotated = mgr.rotate_signing_key("Pixel")
    assert rotated["signing_key_id"] != old_id and rotated["prev_key_id"] == old_id
    sec, dev_now, now = mgr.security, mgr._devices()[0], time.time()
    path, body = "/v1/device/permissions", b""
    # المفتاح الجديد يمر
    assert sec.verify_request(dev_now, method="GET", path=path,
                              headers=_headers(rotated["signing_key"], rotated["signing_key_id"], "GET", path, body, 1),
                              body=body, now=now)[0]
    # القديم خلال مهلة التدوير يمر
    assert sec.verify_request(dev_now, method="GET", path=path,
                              headers=_headers(old_key, old_id, "GET", path, body, 2),
                              body=body, now=now)[0]
    # القديم بعد انتهاء المهلة يُرفض نهائيًا
    expired = dict(dev_now)
    expired["signing_prev_until"] = now - 1
    ok, why = sec.verify_request(expired, method="GET", path=path,
                                 headers=_headers(old_key, old_id, "GET", path, body, 3),
                                 body=body, now=now)
    assert not ok and "مطابق" in (why or "")
    # قائمة الأجهزة تكشف حالة التوقيع فقط بلا أي مادة مفاتيح
    listed = json.dumps(mgr.devices())
    assert '"signing": true' in listed and "signing_key" not in listed


def test_pairing_issues_signing_credentials(tmp_path):
    mgr, token, device = _pair(tmp_path)
    assert device["signing_key"] and device["signing_key_id"]
    assert mgr.auth(token)["id"] == device["id"]
    perms = mgr.device_permissions(device)
    assert perms["signing_required"] is True
    assert set(perms["pc_categories"]) == {"pc:files", "pc:input", "pc:power", "pc:screen"}
    assert not any(perms["pc_categories"].values())  # الجهاز الجديد بلا أي صلاحية كمبيوتر


def test_pc_action_enforces_split_scopes(tmp_path):
    seen = []
    mgr = L.LinkManager(tmp_path, {"pc": lambda action, arg, tok, data=None:
                                   (seen.append(action), {"ok": True, "action": action})[1]},
                        port=0, host="127.0.0.1")
    info = mgr.new_pairing()
    _, device = mgr._pair_with(json.loads(info["payload"])["code"], "Pixel")
    mgr.set_pc_control(True)

    def denied(action):
        try:
            mgr.pc_action({"action": action}, device=device)
            return False
        except PermissionError:
            return True

    assert denied("shutdown") and denied("list_dir")
    mgr.set_device_scope("Pixel", "pc:files", True)
    assert denied("shutdown")               # بلا النطاق الرئيسي: الطاقة مرفوصة
    assert mgr.pc_action({"action": "list_dir", "arg": "C:/"}, device=device)["ok"]
    assert seen[-1] == "list_dir"
    assert denied("status")                 # المراقبة القرائية تحتاج النطاق الرئيسي
    mgr.set_device_scope("Pixel", "pc:control", True)
    assert mgr.pc_action({"action": "shutdown"}, device=device)["ok"]
    assert seen[-1] == "shutdown"


def test_owner_commands_for_split_scopes_and_rotation(tmp_path):
    mgr, token, device = _pair(tmp_path, "Pixel")
    reply, changed = mgr.handle_command("فعّل صلاحية الملفات للجهاز Pixel")
    assert changed and "pc:files" in mgr._device_scopes(mgr._devices()[0])
    reply, changed = mgr.handle_command("وقف صلاحية الشاشة للجهاز Pixel")
    assert changed and "pc:screen" not in mgr._device_scopes(mgr._devices()[0])
    old_id = mgr._devices()[0]["signing_key_id"]
    reply2, changed2 = mgr.handle_command("جدّد مفتاح توقيع الجهاز Pixel")
    assert changed2 and "المفتاح الجديد" in reply2
    assert mgr._devices()[0]["signing_key_id"] != old_id
    reply3, changed3 = mgr.handle_command("جدّد مفتاح جهاز غير موجود")
    assert not changed3 and "لم أجد" in reply3


def test_signed_http_end_to_end(tmp_path):
    mgr, token, device = _pair(tmp_path)
    port = mgr.start()
    base = f"http://127.0.0.1:{port}"
    key, kid = device["signing_key"], device["signing_key_id"]
    state = {"seq": 0}

    def call(method, path, payload=None, *, sign=True, tamper=False, headers_only=None):
        state["seq"] += 1
        body = json.dumps(payload).encode("utf-8") if payload is not None else b""
        headers = {"Authorization": f"Bearer {token}"}
        if headers_only is not None:
            headers.update(headers_only)
        if sign:
            ts, nonce = str(int(time.time())), secrets.token_hex(8)
            sig = S.sign_request(key, method, path, ts, nonce, str(state["seq"]), body)
            if tamper:
                sig = "0" * len(sig)
            headers.update({"X-VEIO-Key-Id": kid, "X-VEIO-Timestamp": ts,
                            "X-VEIO-Nonce": nonce, "X-VEIO-Sequence": str(state["seq"]),
                            "X-VEIO-Signature": sig})
        req = urllib.request.Request(base + path, data=None if method == "GET" else body,
                                     headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    try:
        status, out = call("POST", "/v1/memory", {"fact": "أنا بجرب التوقيع"})
        assert status == 200 and out.get("message")
        status, err = call("POST", "/v1/memory", {"fact": "x"}, sign=False)
        assert status == 401 and "ناقص" in err.get("error", "")
        status, err = call("POST", "/v1/memory", {"fact": "x"}, tamper=True)
        assert status == 401 and "توقيع" in err.get("error", "")
        status, perms = call("GET", "/v1/device/permissions")
        assert status == 200 and set(perms["pc_categories"]) == {"pc:files", "pc:input", "pc:power", "pc:screen"}
        # جهاز قديم بلا مفتاح (قبل طبقة التوقيع): نفس الطلب غير الموقَّع يمر كما كان
        devices = mgr._devices()
        devices[0] = {k: v for k, v in devices[0].items() if not k.startswith("signing")}
        mgr._save_devices(devices)
        status, out = call("POST", "/v1/memory", {"fact": "قديم"}, sign=False)
        assert status == 200
    finally:
        mgr.stop()
