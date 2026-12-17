# -*- coding: utf-8 -*-
"""اختبارات مدقق الإعدادات (pytest)."""

import pytest

from modules.core.loky_link_config_validator import ServerDefaults, from_dict


def test_defaults_valid():
    assert ServerDefaults().validate() == []


def test_range_errors():
    e = ServerDefaults(port=80).validate()
    assert any("المنفذ" in x for x in e)
    e2 = ServerDefaults(max_attachment_mb=0).validate()
    assert any("حد المرفق" in x for x in e2)
    e3 = ServerDefaults(token_ttl_seconds=5).validate()
    assert any("عمر الرمز" in x for x in e3)
    e4 = ServerDefaults(quiet_start_minute=1500).validate()
    assert any("الهادئة" in x for x in e4)


def test_from_dict_partial():
    cfg, errors = from_dict({"port": 9999})
    assert errors == []
    assert cfg.port == 9999
    assert cfg.max_attachment_mb == 20  # البقية افتراضي


def test_from_dict_unknown_key():
    cfg, errors = from_dict({"hack_mode": True})
    assert any("غير معروف" in e for e in errors)


def test_from_dict_type_errors():
    _, e1 = from_dict({"port": "80"})
    assert any("عدد صحيح" in x for x in e1)
    _, e2 = from_dict({"enable_voice": "yes"})
    assert any("منطقية" in x for x in e2)
    # bool ليس عددًا صحيحًا هنا
    _, e3 = from_dict({"port": True})
    assert any("عدد صحيح" in x for x in e3)


def test_from_dict_combined_errors():
    _, errors = from_dict({"port": 80, "ghost": 1, "enable_voice": 5})
    assert len(errors) == 3


def test_valid_override_roundtrip():
    cfg, errors = from_dict({
        "port": 9000,
        "max_attachment_mb": 50,
        "token_ttl_seconds": 600,
        "daily_upload_files": 250,
        "enable_voice": False,
        "enable_notifications": False,
        "quiet_start_minute": 0,
        "quiet_end_minute": 1439,
    })
    assert errors == []
    assert (cfg.port, cfg.max_attachment_mb, cfg.token_ttl_seconds) == (9000, 50, 600)
    assert cfg.enable_voice is False and cfg.enable_notifications is False


def test_boundary_values():
    assert ServerDefaults(port=1024).validate() == []
    assert ServerDefaults(port=65535).validate() == []
    assert ServerDefaults(token_ttl_seconds=30).validate() == []
    assert ServerDefaults(token_ttl_seconds=3600).validate() == []
