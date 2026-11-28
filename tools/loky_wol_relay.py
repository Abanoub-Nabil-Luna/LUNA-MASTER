"""مرحّل التشغيل عن بعد (Wake-on-LAN) لجهاز شغّال دايمًا في البيت (Raspberry Pi، كمبيوتر قديم، أو أي جهاز عليه Python).

الفكرة: لما الكمبيوتر الأساسي يكون مطفي، ما حدّش يقدر يوصله. الجهاز ده (شغّال دايمًا وعليه Tailscale) بيستقبل حزمة
التشغيل من موبايلك عن بعد، ويبعتها broadcast على شبكة البيت فيصحى الكمبيوتر.

التشغيل:   python3 loky_wol_relay.py --port 40009 --allow AA:BB:CC:DD:EE:FF
في لونا (الإعدادات ← تشغيل الكمبيوتر عن بعد): عنوان المرحّل = <عنوان Tailscale للجهاز ده>:40009
الأمان: بيقبل حزم Magic Packet الصحيحة بس، ولـ MAC المسموح بيه فقط (--allow)، وبيبعتها broadcast بس (مفيش أي أوامر تانية).
"""
from __future__ import annotations

import argparse
import re
import socket

PACKET_LEN = 102


def parse_magic(data: bytes) -> str | None:
    """بيرجّع الـMAC (حروف صغيرة بنقطتين) لو الحزمة Magic Packet صحيحة، وإلا None."""
    if len(data) != PACKET_LEN or data[:6] != b"\xff" * 6:
        return None
    mac = data[6:12]
    if data[6:] != mac * 16:
        return None
    return ":".join(f"{b:02x}" for b in mac)


def norm_mac(text: str) -> str | None:
    h = re.sub(r"[^0-9a-fA-F]", "", text or "")
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)).lower() if len(h) == 12 else None


def relay_once(sock: socket.socket, out: socket.socket, allow: set[str], broadcast: str = "255.255.255.255", out_port: int = 9):
    data, addr = sock.recvfrom(512)
    mac = parse_magic(data)
    if mac is None or (allow and mac not in allow):
        return None
    out.sendto(data, (broadcast, out_port))
    return mac, addr


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=40009)
    ap.add_argument("--allow", action="append", default=[], help="MAC مسموح (ممكن تكرره). من غيره بيقبل أي MAC.")
    ap.add_argument("--broadcast", default="255.255.255.255")
    args = ap.parse_args(argv)
    allow = {m for m in (norm_mac(a) for a in args.allow) if m}
    if args.allow and not allow:
        raise SystemExit("MAC غير صالح في --allow")
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", args.port))
    out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    out.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    print(f"المرحّل شغّال على UDP {args.port}. MAC المسموح: {', '.join(sorted(allow)) or 'أي واحد'}")
    while True:
        got = relay_once(sock, out, allow, args.broadcast)
        if got:
            print(f"صحّيت {got[0]} (طلب من {got[1][0]})")


if __name__ == "__main__":
    main()
