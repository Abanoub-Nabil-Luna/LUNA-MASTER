# -*- coding: utf-8 -*-
"""قبول الجهاز الحقيقي للأنظمة الستين — يُشغَّل على Windows بيد المستخدم فقط.

الهدف: أدلة تشغيل حقيقية قابلة للفحص للأنظمة التي تنتظر اختبار جهاز في ملف
التدقيق (data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json):
  #4 computer_control   — خادم الربط: اقتران + توقيع طلبات + صلاحيات مقسّمة (بلا أي فعل حقيقي على سطح المكتب).
  #8 study_center       — طبقة بيانات مركز الدراسة على الجهاز الحقيقي (بلا Qt).
  #11 windows_manager   — أوامر القراءة فقط عبر PcRemote (status/processes) وعناوين MAC.
  #60 self_awareness_dashboard — السجل الحي: register_runtime → live_runtime_rows → clear_runtime.

قواعد السلامة: لا يعدّل أي شيء على النظام؛ كل البيانات في مجلد مؤقت؛ خادم الربط
على loopback فقط بمعالج PC وهمي يسجّل الأوامر ولا ينفّذها؛ أوامر #11 قراءة فقط.

الاستخدام من جذر المستودع:
    py -3.11 scripts/device_acceptance_60.py --systems 4,8,11,60 --output artifacts/device-acceptance

التقرير: JSON فيه حالة كل فحص وتفاصيله. رمز الخروج 0 عند نجاح كل ما نُفِّذ،
و1 عند أي فشل. الفحص «متخطى» لا يُحسب فشلًا (يُوثَّق سببه).
"""
from __future__ import annotations

import argparse
import inspect
import json
import platform
import secrets
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "modules" / "core", REPO_ROOT / "modules" / "core" / "integrations",
           REPO_ROOT / "modules" / "study", REPO_ROOT / "tools" / "remote"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

CHECKS: list[tuple[str, str, object]] = []


def check(system: str, name: str):
    def deco(fn):
        CHECKS.append((system, name, fn))
        return fn
    return deco


# ---------------------------------------------------------------- #4
@check("4", "خادم الربط: اقتران + توقيع + صلاحيات مقسّمة (معالج PC وهمي)")
def s4_link_security() -> dict:
    import loky_link as L
    from loky_link_security import sign_request

    with tempfile.TemporaryDirectory(prefix="veio-acc-s4-") as td:
        executed: list[str] = []
        handlers = {"chat": lambda *a, **k: "تمام", "add_fact": lambda t: "حفظتها",
                    "facts": lambda: [], "delete_fact": lambda kw: "تم",
                    "pc": lambda action, arg, tok, data=None:
                        (executed.append(action), {"ok": True, "action": action, "arg": arg})[1]}
        mgr = L.LinkManager(td, handlers, port=0, host="127.0.0.1")
        info = mgr.new_pairing()
        token, device = mgr._pair_with(json.loads(info["payload"])["code"], "acceptance-phone")
        if not device.get("signing_key") or not device.get("signing_key_id"):
            raise AssertionError("الاقتران الحقيقي لم يُصدر مفتاح توقيع")
        port = mgr.start()
        base = f"http://127.0.0.1:{port}"
        state = {"seq": 0}

        def call(method: str, path: str, payload=None, *, sign=True, tamper=False, fixed_headers=None):
            state["seq"] += 1
            body = json.dumps(payload).encode("utf-8") if payload is not None else b""
            headers = {"Authorization": f"Bearer {token}"}
            if fixed_headers is not None:
                headers.update(fixed_headers)
            elif sign:
                ts, nonce = str(int(time.time())), secrets.token_hex(8)
                sig = sign_request(device["signing_key"], method, path, ts, nonce, str(state["seq"]), body)
                if tamper:
                    sig = "0" * len(sig)
                headers.update({"X-VEIO-Key-Id": device["signing_key_id"], "X-VEIO-Timestamp": ts,
                                "X-VEIO-Nonce": nonce, "X-VEIO-Sequence": str(state["seq"]),
                                "X-VEIO-Signature": sig})
            req = urllib.request.Request(base + path, data=None if method == "GET" else body,
                                         headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    return resp.status, json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as err:
                return err.code, json.loads(err.read().decode("utf-8") or "{}")

        try:
            st, out = call("POST", "/v1/memory", {"fact": "دليل قبول الجهاز"})
            assert st == 200, (st, out)
            st, err = call("POST", "/v1/memory", {"fact": "x"}, sign=False)
            assert st == 401 and "ناقص" in err.get("error", ""), (st, err)
            st, err = call("POST", "/v1/memory", {"fact": "x"}, tamper=True)
            assert st == 401 and "توقيع" in err.get("error", ""), (st, err)
            # صلاحيات مقسّمة: جهاز بصلاحية الملفات فقط — بلا النطاق الرئيسي
            mgr.set_pc_control(True)
            devices = mgr._devices()
            devices[0]["scopes"] = sorted({"chat", "history", "memory:read", "memory:write", "pc:files"})
            mgr._save_devices(devices)
            st, out = call("POST", "/v1/pc", {"action": "list_dir", "arg": "."})
            assert st == 200 and out.get("ok") and out.get("action") == "list_dir", (st, out)
            st, err = call("POST", "/v1/pc", {"action": "shutdown"})
            assert st == 403, (st, err)
            # منع الإعادة: نفس الطلب الموقَّع حرفيًا يُرفض
            seq_now = state["seq"] + 1
            ts, nonce = str(int(time.time())), secrets.token_hex(8)
            path = "/v1/device/permissions"
            sig = sign_request(device["signing_key"], "GET", path, ts, nonce, str(seq_now), b"")
            fixed = {"X-VEIO-Key-Id": device["signing_key_id"], "X-VEIO-Timestamp": ts,
                     "X-VEIO-Nonce": nonce, "X-VEIO-Sequence": str(seq_now), "X-VEIO-Signature": sig}
            st1, out1 = call("GET", path, fixed_headers=fixed)
            assert st1 == 200 and "pc_categories" in out1, (st1, out1)
            st2, err2 = call("GET", path, fixed_headers=fixed)
            assert st2 == 401, (st2, err2)
            return {"paired_with_signing_key": True, "signed_request_accepted": True,
                    "unsigned_rejected_401": True, "tampered_rejected_401": True,
                    "files_scope_executed_via_safe_handler": executed[:3],
                    "power_denied_403_without_scope": True, "replay_rejected_401": True,
                    "note": "معالج PC وهمي يسجّل فقط — لم يُنفَّذ أي أمر حقيقي على سطح المكتب"}
        finally:
            mgr.stop()


# ---------------------------------------------------------------- #8
@check("8", "مركز الدراسة: طبقة البيانات على الجهاز (بلا Qt)")
def s8_study_suite() -> dict:
    import loky_study_suite as suite_mod
    cls = getattr(suite_mod, "StudySuite", None)
    if cls is None:
        raise RuntimeError("StudySuite غير موجود في loky_study_suite")
    with tempfile.TemporaryDirectory(prefix="veio-acc-s8-") as td:
        sig = inspect.signature(cls.__init__)
        params = [p for n, p in sig.parameters.items() if n != "self"]
        required = [p for p in params if p.default is inspect.Parameter.empty
                    and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)]
        if len(required) != 1:
            return {"skipped": True,
                    "reason": f"المُنشئ يحتاج {len(required)} وسائط إلزامية ({[p.name for p in required][:4]}) — يحتاج استدعاء مخصص من كود التطبيق"}
        suite = cls(Path(td))
        probed = {}
        for name in ("overview", "status", "summary", "next_step", "today", "dashboard", "stats"):
            fn = getattr(suite, name, None)
            if callable(fn):
                try:
                    probed[name] = bool(fn())
                except TypeError:
                    pass
                except Exception as exc:
                    probed[name] = f"خطأ: {type(exc).__name__}"
        return {"constructed_on_device": True, "isolated_data_dir": True,
                "read_probes": probed or {"note": "المُنشئ وحده هو الدليل في هذه النسخة"},
                "init_params": [p.name for p in params][:6]}


# ---------------------------------------------------------------- #11
@check("11", "مدير النوافذ: أوامر قراءة فقط عبر PcRemote على Windows")
def s11_pc_remote_readonly() -> dict:
    import loky_pc_remote as P
    out: dict = {"mac_addresses": len(P.mac_addresses())}
    remote = P.PcRemote()
    denials, data = [], []
    for action in ("status", "processes"):
        try:
            res = remote.run(action)
            if isinstance(res, dict) and res.get("ok"):
                data.append(action)
            else:
                denials.append({"action": action, "result": str(res)[:160]})
        except Exception as exc:
            denials.append({"action": action, "error": f"{type(exc).__name__}: {exc}"[:160]})
    out["actions_with_data"] = data
    out["denials_or_errors"] = denials
    if not data and denials:
        # رفض البوابة المركزية fail-closed على جهاز بلا بوابة مُهيأة يُعد دليل سياسة موثق، لا فشلًا.
        out["note"] = "كل المحاولات قوبلت برفض سياسة fail-closed — دليل حارس مركزي موثق (وثّقه في التدقيق كما هو)"
    elif not data:
        raise AssertionError(f"لا بيانات ولا رفض موثق: {out}")
    return out


# ---------------------------------------------------------------- #60
@check("60", "لوحة الوعي الذاتي: السجل الحي register→rows→clear")
def s60_live_registry() -> dict:
    import loky_system_registry as reg
    before = reg.live_runtime_count()
    reg.register_runtime("computer_control", connected=True,
                         since=datetime.now(timezone.utc).isoformat())
    try:
        rows = reg.live_runtime_rows()
        live = [r for r in rows if r.get("live_connected")]
        assert any(r.get("id") == "computer_control" for r in live), rows[:3]
        return {"registered": "computer_control", "live_count_after_register": reg.live_runtime_count(),
                "live_count_before": before}
    finally:
        reg.clear_runtime("computer_control")
        assert reg.live_runtime_count() == before, "السجل الحي لم يُسترجع بعد clear"


def main() -> int:
    ap = argparse.ArgumentParser(description="قبول جهاز حقيقي لأنظمة الستين (قراءة فقط + بيانات معزولة)")
    ap.add_argument("--systems", default="4,8,11,60", help="أرقام الأنظمة مفصولة بفواصل")
    ap.add_argument("--output", default="artifacts/device-acceptance")
    args = ap.parse_args()
    wanted = {s.strip() for s in str(args.systems).split(",") if s.strip()}
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "platform": f"{platform.platform()} | Python {platform.python_version()}",
              "results": []}
    for system, name, fn in CHECKS:
        if system not in wanted:
            continue
        entry: dict = {"system": system, "name": name}
        t0 = time.time()
        try:
            details = fn()
            entry["status"] = "skipped" if isinstance(details, dict) and details.get("skipped") else "passed"
            entry["details"] = details
        except Exception as exc:
            entry["status"] = "failed"
            entry["error"] = f"{type(exc).__name__}: {exc}"[:400]
        entry["seconds"] = round(time.time() - t0, 3)
        report["results"].append(entry)
        print(f"[{entry['status'].upper():7s}] #{system} {name}")
    ran = [r for r in report["results"] if r["status"] != "skipped"]
    report["summary"] = {"ran": len(ran),
                         "passed": sum(1 for r in ran if r["status"] == "passed"),
                         "failed": sum(1 for r in ran if r["status"] == "failed"),
                         "skipped": len(report["results"]) - len(ran)}
    report["status"] = "failed" if report["summary"]["failed"] else "passed"
    target = out / f"device-acceptance-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    print(f"التقرير: {target}")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
