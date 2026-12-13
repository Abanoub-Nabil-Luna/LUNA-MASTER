"""Fail-closed tests for the VEIO companion-link transport."""
import ssl
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core" / "integrations"))

from veio_link_transport import (
    LinkTransportError,
    build_server_tls_context,
    client_allowed_for_transport,
    resolve_link_transport,
)


def test_default_transport_is_loopback_only(monkeypatch):
    for name in (
        "VEIO_LINK_HOST",
        "VEIO_LINK_TLS_CERTFILE",
        "VEIO_LINK_TLS_KEYFILE",
        "VEIO_LINK_ALLOW_INSECURE_LAN",
    ):
        monkeypatch.delenv(name, raising=False)

    cfg = resolve_link_transport()
    assert cfg.host == "127.0.0.1"
    assert cfg.scheme == "http"
    assert cfg.tls_certfile is None
    assert not cfg.allow_insecure_lan


def test_non_loopback_http_is_rejected_by_default(monkeypatch):
    monkeypatch.delenv("VEIO_LINK_TLS_CERTFILE", raising=False)
    monkeypatch.delenv("VEIO_LINK_TLS_KEYFILE", raising=False)
    monkeypatch.delenv("VEIO_LINK_ALLOW_INSECURE_LAN", raising=False)

    with pytest.raises(LinkTransportError, match="دون TLS"):
        resolve_link_transport(host="0.0.0.0")


def test_plaintext_lan_requires_explicit_opt_in_and_private_peers():
    cfg = resolve_link_transport(host="0.0.0.0", allow_insecure_lan=True)
    assert cfg.scheme == "http"
    assert client_allowed_for_transport("192.168.1.44", cfg.scheme, cfg.allow_insecure_lan)
    assert client_allowed_for_transport("127.0.0.1", cfg.scheme, cfg.allow_insecure_lan)
    assert not client_allowed_for_transport("100.90.10.2", cfg.scheme, cfg.allow_insecure_lan)
    assert not client_allowed_for_transport("8.8.8.8", cfg.scheme, cfg.allow_insecure_lan)


def test_tls_pair_must_be_configured_together(monkeypatch):
    monkeypatch.setenv("VEIO_LINK_TLS_CERTFILE", "cert.pem")
    monkeypatch.delenv("VEIO_LINK_TLS_KEYFILE", raising=False)
    with pytest.raises(LinkTransportError, match="معًا"):
        resolve_link_transport()


def test_tls_requires_existing_certificate_and_key(tmp_path):
    with pytest.raises(LinkTransportError, match="غير موجودة"):
        resolve_link_transport(
            host="0.0.0.0",
            tls_certfile=str(tmp_path / "missing-cert.pem"),
            tls_keyfile=str(tmp_path / "missing-key.pem"),
        )


def test_tls_context_uses_tls_12_minimum_and_hides_load_error(monkeypatch, tmp_path):
    cert = tmp_path / "cert.pem"
    key = tmp_path / "key.pem"
    cert.write_text("dummy certificate", encoding="utf-8")
    key.write_text("dummy key", encoding="utf-8")

    def fake_load(self, certfile, keyfile):
        assert certfile == str(cert)
        assert keyfile == str(key)

    monkeypatch.setattr(ssl.SSLContext, "load_cert_chain", fake_load)
    context = build_server_tls_context(str(cert), str(key))
    assert context.minimum_version == ssl.TLSVersion.TLSv1_2


def test_public_address_never_allowed_for_plaintext_even_with_opt_in():
    with pytest.raises(LinkTransportError, match="عنوان عام"):
        resolve_link_transport(host="8.8.8.8", allow_insecure_lan=True)
