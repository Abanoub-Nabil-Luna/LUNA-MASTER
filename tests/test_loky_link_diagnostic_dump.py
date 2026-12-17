# -*- coding: utf-8 -*-
"""اختبارات التفريغ التشخيصي — pytest محلي خالص."""

from modules.core.loky_link_diagnostic_dump import (
    build_dump,
    dump_size_ok,
    scrub_mapping,
    scrub_path,
)


def test_scrub_mapping():
    d = {"version": "1.0", "token": "abc", "API_KEY": "x", "note": "salam"}
    s = scrub_mapping(d)
    assert s["version"] == "1.0"
    assert s["token"] == "[محجوب]"
    assert s["API_KEY"] == "[محجوب]"
    assert s["note"] == "salam"
    assert d["token"] == "abc"  # الأصل لم يتغير


def test_scrub_path():
    assert scrub_path("C:\\Users\\abano\\file.txt") == "C:\\Users\\<user>\\file.txt"
    assert scrub_path("/home/omar/data.db") == "/home/<user>/data.db"
    assert scrub_path("plain.txt") == "plain.txt"


def test_build_dump_orders_and_hides():
    sections = [
        {"name": "الجهاز", "data": {"os": "android", "token": "topsecret"}},
        {"name": "شبكة", "data": {"host": "127.0.0.1", "port": 8765}},
        {"name": "فارغ", "data": {}},
    ]
    text = build_dump(sections)
    lines = text.split("\n")
    assert lines[0] == "[الجهاز]"
    assert "os=android" in lines
    assert "token=[محجوب]" in lines
    assert "topsecret" not in text
    assert "[فارغ]" not in text
    # مفاتيح مرتبة
    device_keys = [l.split("=")[0] for l in lines[1:3]]
    assert device_keys == sorted(device_keys, key=str)


def test_dump_size():
    text = build_dump([{"name": "s", "data": {"a": 1}}])
    assert dump_size_ok(text)
    assert not dump_size_ok("")
    assert not dump_size_ok("x" * 20_001)
