"""الوصول من بعيد (Tailscale) والتشغيل عن بعد (Wake-on-LAN): مرحّل، عناوين MAC، وعنوان الربط."""
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "remote"))
sys.path.insert(0, str(ROOT / "modules" / "core"))
import loky_wol_relay as R  # noqa: E402
import loky_link as L  # noqa: E402
import loky_pc_remote as P  # noqa: E402


def magic(mac="aa:bb:cc:dd:ee:ff"):
    raw = bytes.fromhex(mac.replace(":", ""))
    return b"\xff" * 6 + raw * 16


def test_parse_magic_packet():
    assert R.parse_magic(magic()) == "aa:bb:cc:dd:ee:ff"
    assert R.parse_magic(magic()[:-1]) is None
    assert R.parse_magic(b"\x00" * 102) is None
    bad = bytearray(magic()); bad[50] ^= 1
    assert R.parse_magic(bytes(bad)) is None
    assert R.norm_mac("AA-BB-CC-DD-EE-FF") == "aa:bb:cc:dd:ee:ff" and R.norm_mac("xyz") is None


def test_relay_forwards_only_allowed_valid_packets():
    inp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); inp.bind(("127.0.0.1", 0)); inp.settimeout(2)
    sink = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sink.bind(("127.0.0.1", 0)); sink.settimeout(2)
    out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    send = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    allow = {"aa:bb:cc:dd:ee:ff"}
    # مرفوض: MAC مش مسموح
    send.sendto(magic("11:22:33:44:55:66"), inp.getsockname())
    assert R.relay_once(inp, out, allow, "127.0.0.1", sink.getsockname()[1]) is None
    # مرفوض: مش Magic Packet
    send.sendto(b"hello", inp.getsockname())
    assert R.relay_once(inp, out, allow, "127.0.0.1", sink.getsockname()[1]) is None
    # مقبول
    send.sendto(magic(), inp.getsockname())
    got = R.relay_once(inp, out, allow, "127.0.0.1", sink.getsockname()[1])
    assert got and got[0] == "aa:bb:cc:dd:ee:ff"
    assert sink.recvfrom(512)[0] == magic()
    for s in (inp, sink, out, send):
        s.close()


def test_mac_addresses_format():
    for m in P.mac_addresses():
        assert len(m.split(":")) == 6 and m == m.lower()


def test_pairing_info_has_remote_when_tailscale(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "tailscale_ip", lambda: "100.101.102.103")
    mgr = L.LinkManager(tmp_path, {"chat": lambda *a: ""}, port=0, host="127.0.0.1")
    info = mgr.new_pairing()
    assert info["remote"] == "100.101.102.103" and '"remote": "100.101.102.103"' in info["payload"]
    monkeypatch.setattr(L, "tailscale_ip", lambda: None)
    info = mgr.new_pairing()
    assert info["remote"] is None and "remote" not in info["payload"]
    assert L.is_local_client("100.101.102.103", "192.168.1.5")
    assert not L.is_local_client("8.8.8.8", "192.168.1.5")
