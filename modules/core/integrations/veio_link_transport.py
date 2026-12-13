"""Fail-closed transport configuration for the VEIO mobile companion link.

The link server is intentionally loopback-only unless a TLS certificate is
configured or the owner explicitly opts into private-LAN HTTP for development.
Never use the insecure-LAN option over the public Internet, Tailscale, or any
untrusted network.
"""
from __future__ import annotations

import ipaddress
import os
import ssl
from dataclasses import dataclass
from pathlib import Path


class LinkTransportError(RuntimeError):
    """Raised when the remote link transport cannot be configured safely."""


@dataclass(frozen=True)
class LinkTransport:
    host: str
    scheme: str
    tls_certfile: str | None
    tls_keyfile: str | None
    allow_insecure_lan: bool


def _loopback_host(host: str) -> bool:
    value = str(host or "").strip().strip("[]").lower()
    if value == "localhost":
        return True
    try:
        return ipaddress.ip_address(value).is_loopback
    except ValueError:
        return False


def resolve_link_transport(
    *,
    host: str | None = None,
    tls_certfile: str | None = None,
    tls_keyfile: str | None = None,
    allow_insecure_lan: bool | None = None,
) -> LinkTransport:
    cert = str(tls_certfile or os.environ.get("VEIO_LINK_TLS_CERTFILE", "")).strip() or None
    key = str(tls_keyfile or os.environ.get("VEIO_LINK_TLS_KEYFILE", "")).strip() or None
    if bool(cert) != bool(key):
        raise LinkTransportError(
            "يجب ضبط VEIO_LINK_TLS_CERTFILE وVEIO_LINK_TLS_KEYFILE معًا."
        )

    if allow_insecure_lan is None:
        allow_insecure_lan = os.environ.get("VEIO_LINK_ALLOW_INSECURE_LAN", "").strip() == "1"

    chosen_host = str(host or os.environ.get("VEIO_LINK_HOST", "")).strip()
    if not chosen_host:
        if cert and key:
            chosen_host = "0.0.0.0"
        elif allow_insecure_lan:
            chosen_host = "0.0.0.0"
        else:
            chosen_host = "127.0.0.1"

    if cert and key:
        if not Path(cert).expanduser().is_file() or not Path(key).expanduser().is_file():
            raise LinkTransportError("ملفات شهادة TLS أو المفتاح الخاص غير موجودة.")
        return LinkTransport(chosen_host, "https", str(Path(cert).expanduser()), str(Path(key).expanduser()), bool(allow_insecure_lan))

    if _loopback_host(chosen_host):
        return LinkTransport(chosen_host, "http", None, None, bool(allow_insecure_lan))

    if not allow_insecure_lan:
        raise LinkTransportError(
            "تم رفض فتح ربط VEIO على الشبكة دون TLS. اضبط شهادة TLS موثوقة، "
            "أو VEIO_LINK_ALLOW_INSECURE_LAN=1 لشبكة خاصة موثوقة فقط."
        )

    # Do not permit an explicit public IP, Tailscale CGNAT address, or hostname
    # for plaintext transport. Wildcard bind is allowed only because every
    # incoming peer is checked again against RFC1918 addresses in the handler.
    try:
        addr = ipaddress.ip_address(chosen_host.strip("[]"))
    except ValueError:
        addr = None
    if addr is not None and not (addr.is_private and not addr.is_loopback and addr not in ipaddress.ip_network("100.64.0.0/10")):
        if not (addr.is_unspecified):
            raise LinkTransportError("HTTP غير المشفّر مسموح فقط على شبكة RFC1918 خاصة، وليس على عنوان عام.")
    elif addr is None and chosen_host not in ("0.0.0.0", "::"):
        raise LinkTransportError("لا تستخدم اسم مضيف أو عنوانًا عامًا مع HTTP غير المشفّر.")
    return LinkTransport(chosen_host, "http", None, None, True)


def build_server_tls_context(certfile: str | None, keyfile: str | None) -> ssl.SSLContext:
    if not certfile or not keyfile:
        raise LinkTransportError("إعداد TLS غير مكتمل.")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.options |= getattr(ssl, "OP_NO_COMPRESSION", 0)
    context.set_alpn_protocols(["http/1.1"])
    try:
        context.load_cert_chain(certfile=certfile, keyfile=keyfile)
    except (OSError, ssl.SSLError) as error:
        raise LinkTransportError(f"تعذّر تحميل شهادة TLS: {type(error).__name__}") from error
    return context


def client_allowed_for_transport(client_ip: str, scheme: str, allow_insecure_lan: bool) -> bool:
    try:
        addr = ipaddress.ip_address(str(client_ip).split("%")[0])
    except ValueError:
        return False
    if getattr(addr, "ipv4_mapped", None):
        addr = addr.ipv4_mapped
    if scheme == "https":
        return True
    if addr.is_loopback:
        return True
    if not allow_insecure_lan:
        return False
    tailscale = ipaddress.ip_network("100.64.0.0/10")
    return addr.version == 4 and addr.is_private and addr not in tailscale
