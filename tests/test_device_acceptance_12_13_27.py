# -*- coding: utf-8 -*-
"""اختبارات سكريبت قبول الجهاز 12/13/27 — offscreen بالحقن، بلا psutil ولا شبكة."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "device_acceptance_12_13_27.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("device_acceptance_12_13_27", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeDiag:
    def __init__(self, health=None, net=None, probe=None):
        self._health = health or {"available": False, "reason": "not_set"}
        self._net = net or {"available": False}
        self._probe = probe or {"reachable": False}

    def system_health(self):
        return dict(self._health)

    def network_interfaces(self):
        return json.loads(json.dumps(self._net))

    def test_internet_connectivity(self):
        return dict(self._probe)


_HEALTH_OK = {
    "available": True, "platform": "Windows", "cpu_percent": 12.5,
    "cpu_logical_cores": 8, "memory": {"percent": 55.0},
    "swap": {"percent": 3.0}, "system_drive": {"percent": 61.0},
    "uptime_seconds": 7200,
    "temperature": {"available": False, "reason": "platform_sensor_not_exposed"},
}

_NET_OK = {
    "available": True,
    "interfaces": [
        {"name": "Ethernet", "is_up": True, "speed_mbps": 1000, "mtu": 1500,
         "bytes_sent": 10, "bytes_received": 20},
        {"name": "Wi-Fi", "is_up": False, "speed_mbps": 0, "mtu": 1500,
         "bytes_sent": 0, "bytes_received": 0},
    ],
    "privacy_note": "IP and MAC addresses are intentionally omitted.",
}

_PROBE_OK = {"reachable": True, "target": "1.1.1.1:443", "latency_ms": 25.0,
             "probe": "TCP handshake only; no application data sent"}


def test_s12_passes_and_documents_missing_temperature(mod, monkeypatch):
    monkeypatch.setattr(mod, "_diagnostics", lambda: _FakeDiag(health=_HEALTH_OK))
    result = mod.s12_hardware_readings()
    assert result["status"] == "passed"
    assert result["evidence"]["cpu_percent"] == 12.5
    assert "قيد" in result["note"]  # غياب الحرارة موثق بوصفه قيد منصة


def test_s12_blocks_when_psutil_missing(mod, monkeypatch):
    monkeypatch.setattr(mod, "_diagnostics",
                        lambda: _FakeDiag(health={"available": False, "reason": "psutil_not_installed"}))
    assert mod.s12_hardware_readings()["status"] == "blocked"


def test_s13_fails_on_privacy_leak(mod, monkeypatch):
    leak = json.loads(json.dumps(_NET_OK))
    leak["interfaces"][0]["ip"] = "192.168.1.5"
    monkeypatch.setattr(mod, "_diagnostics",
                        lambda: _FakeDiag(net=leak, probe=_PROBE_OK))
    result = mod.s13_network_readonly()
    assert result["status"] == "failed"
    assert result["evidence"]["no_ip_or_mac_keys"] is False


def test_s13_passes_with_unreachable_probe(mod, monkeypatch):
    probe = dict(_PROBE_OK, reachable=False, error="timeout")
    monkeypatch.setattr(mod, "_diagnostics",
                        lambda: _FakeDiag(net=_NET_OK, probe=probe))
    result = mod.s13_network_readonly()
    assert result["status"] == "passed"
    assert result["evidence"]["interfaces_count"] == 2
    assert result["evidence"]["up_count"] == 1
    assert "غير قابل للوصول" in result["note"]


def test_s13_skip_probe_flag(mod, monkeypatch):
    monkeypatch.setattr(mod, "_diagnostics",
                        lambda: _FakeDiag(net=_NET_OK, probe=_PROBE_OK))
    result = mod.s13_network_readonly(skip_probe=True)
    assert result["status"] == "passed"
    assert result["evidence"]["probe"] == {"skipped": True}


def test_s27_gates_verified_against_real_main_py(mod, monkeypatch):
    class _Caps:
        def enabled(self, name):
            return False

    monkeypatch.setattr(mod, "_capabilities", lambda: _Caps())
    if not mod.MAIN_PY.exists():
        pytest.skip("main.py not found")
    result = mod.s27_camera_gates()
    assert result["status"] == "passed"
    assert all(result["evidence"]["gates"].values())
    assert result["evidence"]["camera_recognition_enabled_now"] is False
    assert result["evidence"]["manual_live_steps"]


def test_s27_blocks_without_capabilities(mod, monkeypatch):
    def _boom():
        raise RuntimeError("lok_capabilities غير متاح في هذه البيئة")

    monkeypatch.setattr(mod, "_capabilities", _boom)
    assert mod.s27_camera_gates()["status"] == "blocked"


def test_main_writes_report_and_exit_code(mod, tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "_diagnostics",
                        lambda: _FakeDiag(health=_HEALTH_OK, net=_NET_OK, probe=_PROBE_OK))
    class _Caps:
        def enabled(self, name):
            return False

    monkeypatch.setattr(mod, "_capabilities", lambda: _Caps())
    out = tmp_path / "reports"
    code = mod.main(["--systems", "12,13,27", "--output", str(out)])
    assert code == 0
    report = json.loads((out / "device-acceptance-12-13-27.json").read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    assert set(report["systems"]) == {"12", "13", "27"}
    assert report["summary"]["failed"] == 0


def test_main_unknown_system_counts_as_failure(mod, tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "_diagnostics", lambda: _FakeDiag())
    out = tmp_path / "reports2"
    code = mod.main(["--systems", "99", "--output", str(out)])
    assert code == 1
    report = json.loads((out / "device-acceptance-12-13-27.json").read_text(encoding="utf-8"))
    assert report["systems"]["99"]["status"] == "unknown"
