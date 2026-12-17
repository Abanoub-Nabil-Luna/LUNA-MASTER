"""اختبارات luna_crc16 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_crc16 import crc16, crc16_bytes, crc16_hex, models, verify


def test_modbus_known_vector():
    assert crc16(b"123456789", "modbus") == 0x4B37


def test_ccitt_false_known_vector():
    assert crc16(b"123456789", "ccitt-false") == 0x29B1


def test_xmodem_known_vector():
    assert crc16(b"123456789", "xmodem") == 0x31C3


def test_kermit_known_vector():
    assert crc16(b"123456789", "kermit") == 0x2189


def test_empty_data():
    assert crc16(b"", "modbus") == 0xFFFF
    assert crc16(b"", "xmodem") == 0x0000
    assert crc16(b"", "ccitt-false") == 0xFFFF


def test_str_input_uses_utf8():
    assert crc16("123456789", "modbus") == crc16("123456789".encode("utf-8"), "modbus")


def test_hex_format():
    value = crc16(b"123456789", "modbus")
    assert crc16_hex(b"123456789", "modbus") == format(value, "04x")
    assert len(crc16_hex(b"abc", "modbus")) == 4


def test_bytes_output():
    value = crc16(b"123456789", "modbus")
    assert crc16_bytes(b"123456789", "modbus") == bytes([value >> 8, value & 0xFF])


def test_verify_helper():
    assert verify(b"123456789", 0x4B37, "modbus") is True
    assert verify(b"123456789", 0x0000, "modbus") is False


def test_models_list():
    names = models()
    assert "modbus" in names
    assert "xmodem" in names
    assert len(names) == 5


def test_unknown_model_raises():
    try:
        crc16(b"data", "nope")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sensitivity_to_change():
    a = crc16(b"payload A", "modbus")
    b = crc16(b"payload B", "modbus")
    assert a != b


def test_unicode_input():
    v1 = crc16("سلام", "modbus")
    assert v1 == crc16("سلام".encode("utf-8"), "modbus")
