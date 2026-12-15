from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from luna_system_diagnostics import LunaSystemDiagnostics


class FakePsutil:
    def cpu_percent(self, interval=0):
        assert interval >= 0
        return 37.5

    def virtual_memory(self):
        return SimpleNamespace(total=16_000, available=8_000, used=8_000, percent=50.0)

    def swap_memory(self):
        return SimpleNamespace(total=4_000, used=500, percent=12.5)

    def disk_usage(self, path):
        assert Path(path).is_absolute()
        return SimpleNamespace(total=100_000, free=25_000, used=75_000, percent=75.0)

    def cpu_count(self, logical=True):
        return 8

    def boot_time(self):
        return 1_700_000_000

    def pids(self):
        return list(range(12))

    def Process(self):
        return SimpleNamespace(memory_info=lambda: SimpleNamespace(rss=2_097_152))

    def sensors_temperatures(self):
        return {"cpu_thermal": [SimpleNamespace(current=48.5, label="Package")]}

    def net_if_stats(self):
        return {
            "Ethernet": SimpleNamespace(isup=True, speed=1000, mtu=1500),
            "Wi-Fi": SimpleNamespace(isup=False, speed=0, mtu=1500),
        }

    def net_io_counters(self, pernic=True):
        assert pernic is True
        return {
            "Ethernet": SimpleNamespace(bytes_sent=123, bytes_recv=456),
            "Wi-Fi": SimpleNamespace(bytes_sent=7, bytes_recv=9),
        }


class FakeConnection:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeSocket:
    def __init__(self):
        self.calls = []
        self.connection = FakeConnection()

    def create_connection(self, address, timeout):
        self.calls.append((address, timeout))
        return self.connection


def test_system_health_is_read_only_bounded_and_reports_optional_temperature(tmp_path):
    diagnostics = LunaSystemDiagnostics(tmp_path, psutil_module=FakePsutil())
    result = diagnostics.system_health()

    assert result["available"] is True
    assert result["cpu_percent"] == 37.5
    assert result["cpu_logical_cores"] == 8
    assert result["memory"]["percent"] == 50.0
    assert result["system_drive"]["free_bytes"] == 25_000
    assert result["process_count"] == 12
    assert result["process_memory_rss_bytes"] == 2_097_152
    assert result["temperature"]["available"] is True
    assert result["temperature"]["readings"][0]["current_c"] == 48.5
    assert "ip_addresses" not in result
    assert "mac_addresses" not in result


def test_process_rss_is_optional_when_platform_does_not_expose_process(tmp_path):
    class NoProcessPsutil(FakePsutil):
        Process = None

    diagnostics = LunaSystemDiagnostics(tmp_path, psutil_module=NoProcessPsutil())
    result = diagnostics.system_health()
    assert result["available"] is True
    assert result["process_memory_rss_bytes"] == 0


def test_network_interfaces_omit_ip_and_mac_addresses(tmp_path):
    diagnostics = LunaSystemDiagnostics(tmp_path, psutil_module=FakePsutil())
    result = diagnostics.network_interfaces()

    assert result["available"] is True
    assert [row["name"] for row in result["interfaces"]] == ["Ethernet", "Wi-Fi"]
    assert result["interfaces"][0]["is_up"] is True
    assert result["interfaces"][0]["bytes_received"] == 456
    assert all("ip_addresses" not in row and "mac_addresses" not in row for row in result["interfaces"])


def test_internet_probe_uses_only_fixed_tcp_target_and_closes_socket(tmp_path):
    fake_socket = FakeSocket()
    diagnostics = LunaSystemDiagnostics(
        tmp_path,
        psutil_module=FakePsutil(),
        socket_module=fake_socket,
    )

    result = diagnostics.test_internet_connectivity()

    assert result["reachable"] is True
    assert result["target"] == "1.1.1.1:443"
    assert fake_socket.calls == [(("1.1.1.1", 443), 2.5)]
    assert fake_socket.connection.closed is True
    assert "no application data" in result["probe"]


def test_internet_probe_failure_returns_error_type_without_exception_text(tmp_path):
    class FailingSocket:
        def create_connection(self, address, timeout):
            raise OSError("private endpoint details")

    diagnostics = LunaSystemDiagnostics(
        tmp_path,
        psutil_module=FakePsutil(),
        socket_module=FailingSocket(),
    )
    result = diagnostics.test_internet_connectivity()
    assert result["reachable"] is False
    assert result["error"] == "OSError"
    assert "private endpoint details" not in str(result)


def test_missing_psutil_reports_setup_without_breaking_application(tmp_path):
    diagnostics = LunaSystemDiagnostics(tmp_path)

    def no_psutil():
        return None

    # Force a module resolver that deterministically simulates an absent optional library.
    diagnostics._psutil_module = no_psutil
    assert diagnostics.system_health() == {
        "available": False, "reason": "psutil_not_installed"
    }
    assert diagnostics.network_interfaces() == {
        "available": False, "reason": "psutil_not_installed"
    }


def test_observability_unified_record_boot_pages_resources(tmp_path):
    """المرحلة 24: سجل موحد واحد — إقلاع + أزمنة صفحات + موارد، بلا بيانات محادثة."""
    diag = LunaSystemDiagnostics(tmp_path, psutil_module=None)
    diag.record_boot_started()
    diag.record_page_loaded('chat', 0.12)
    diag.record_page_loaded('settings', 0.03)
    diag.record_page_loaded('chat', 0.05)
    boot = diag.record_boot_completed()
    assert boot >= 0.0
    snap = diag.observability_snapshot()
    assert snap['boot_seconds'] == boot
    assert snap['page_events_total'] == 3
    assert snap['slowest_page']['page'] == 'chat'
    assert [e['page'] for e in snap['page_events']] == ['chat', 'settings', 'chat']
    assert 'resources' in snap


def test_observability_rejects_bad_page_names_and_limits_memory(tmp_path):
    diag = LunaSystemDiagnostics(tmp_path, psutil_module=None)
    diag.record_page_loaded('', 1.0)
    diag.record_page_loaded(None, 1.0)
    diag.record_page_loaded('x', 'not-a-number')
    assert getattr(diag, 'page_events', []) == []
    for i in range(80):
        diag.record_page_loaded(f'p{i}', 0.01)
    assert len(diag.page_events) <= 60, 'ring must stay bounded (8GB RAM device)'
    assert 'نص محادثة سرية' not in str(diag.observability_snapshot())


def test_observability_boot_without_start_returns_negative(tmp_path):
    diag = LunaSystemDiagnostics(tmp_path, psutil_module=None)
    assert diag.record_boot_completed() == -1.0


def test_detect_anomalies_flags_slow_boot_slow_page_low_memory(tmp_path):
    class LowMemPsutil(FakePsutil):
        def virtual_memory(self):
            return SimpleNamespace(total=8_000_000_000, available=100_000_000,
                                   used=7_900_000_000, percent=98.0)

    diagnostics = LunaSystemDiagnostics(tmp_path, psutil_module=LowMemPsutil())
    diagnostics.boot_seconds = 31.4
    diagnostics.record_page_loaded("chat", 14.2)
    diagnostics.record_page_loaded("settings", 0.4)
    anomalies = diagnostics.detect_anomalies()
    kinds = {a["kind"] for a in anomalies}
    assert "slow_boot" in kinds and "slow_page" in kinds and "low_memory" in kinds
    assert all("chat" != a.get("page") or a["kind"] == "slow_page" for a in anomalies)
    snapshot = diagnostics.observability_snapshot()
    assert snapshot["anomalies"] == anomalies


def test_detect_anomalies_stay_silent_on_healthy_values(tmp_path):
    class HealthyPsutil(FakePsutil):
        def virtual_memory(self):
            return SimpleNamespace(total=8_000_000_000, available=4_000_000_000,
                                   used=4_000_000_000, percent=50.0)

    diagnostics = LunaSystemDiagnostics(tmp_path, psutil_module=HealthyPsutil())
    diagnostics.boot_seconds = 6.0
    diagnostics.record_page_loaded("home", 1.2)
    assert diagnostics.detect_anomalies() == []
    diagnostics.boot_seconds = None
    diagnostics.page_events = []
    diagnostics._psutil = None
    assert diagnostics.detect_anomalies() == []  # لا psutil = لا ادعاء بأعطال
