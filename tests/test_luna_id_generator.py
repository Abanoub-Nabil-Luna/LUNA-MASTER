"""اختبارات مولد المعرفات: تسلسل حتمي، تحقق، ورصد أخطاء الكتابة."""

import pytest

from modules.core.luna_id_generator import (
    DeterministicIdGenerator,
    IdGenError,
    check_digits,
)


# -- البادئات -----------------------------------------------------------------

def test_register_prefix_rules():
    generator = DeterministicIdGenerator()
    generator.register_prefix("LUNA")
    assert len(generator) == 1
    with pytest.raises(IdGenError) as dup:
        generator.register_prefix("LUNA")
    assert dup.value.code == "prefix_duplicate"
    with pytest.raises(IdGenError) as bad_pattern:
        generator.register_prefix("1BAD")
    assert bad_pattern.value.code == "prefix_invalid"
    with pytest.raises(IdGenError) as bad_lower:
        generator.register_prefix("luna")
    assert bad_lower.value.code == "prefix_invalid"
    with pytest.raises(IdGenError) as unknown:
        generator.next_id("GHOST")
    assert unknown.value.code == "prefix_unknown"


# -- الإصدار ------------------------------------------------------------------

def test_next_id_sequential_with_check_digits():
    generator = DeterministicIdGenerator()
    generator.register_prefix("TASK")
    first = generator.next_id("TASK")
    second = generator.next_id("TASK")
    assert first.startswith("TASK-000001-")
    assert second.startswith("TASK-000002-")
    assert first != second
    assert generator.current_sequence("TASK") == 2
    assert generator.verify_id(first) and generator.verify_id(second)
    with pytest.raises(IdGenError) as wrong_prefix:
        check_digits("TASK-1")
    # جسم بشرطة مقبول (حرف غير أبجدي رقمي)؟ الشرطة غير مسموحة في الجسم.
    assert wrong_prefix.value.code == "body_invalid"


def test_verify_detects_single_char_typos():
    generator = DeterministicIdGenerator()
    generator.register_prefix("DOC")
    valid = generator.next_id("DOC")
    prefix, sequence, check = valid.split("-")
    # تغيير منزلة واحدة في التسلسل يكسر التحقق.
    tampered_sequence = "000009" if sequence != "000009" else "000008"
    assert not generator.verify_id(prefix + "-" + tampered_sequence + "-" + check)
    # تغيير رقم التحقق يكسر التحقق.
    tampered_check = "00" if check != "00" else "01"
    assert not generator.verify_id(prefix + "-" + sequence + "-" + tampered_check)
    assert generator.verify_id(valid)


def test_verify_rejects_malformed_ids():
    generator = DeterministicIdGenerator()
    generator.register_prefix("OK1")
    assert not generator.verify_id("")
    assert not generator.verify_id("OK1-1-5")            # بنية خاطئة
    assert not generator.verify_id("OK1-000001-99")      # تحقق خاطئ
    assert not generator.verify_id("GHOST-000001-00")    # بادئة غير مسجلة
    with pytest.raises(IdGenError):
        generator.verify_id(5)  # type: ignore[arg-type]


# -- الحتمية والسقوف ------------------------------------------------------------

def test_same_seed_same_sequence():
    def build():
        generator = DeterministicIdGenerator()
        generator.register_prefix("FIX")
        return [generator.next_id("FIX") for _ in range(3)]

    assert build() == build()


def test_sequence_exhaustion():
    generator = DeterministicIdGenerator()
    generator.register_prefix("MAXI")
    generator._state.prefixes["MAXI"].counter = 999_999
    with pytest.raises(IdGenError) as exhausted:
        generator.next_id("MAXI")
    assert exhausted.value.code == "sequence_exhausted"


def test_check_digits_stable_and_distinct():
    assert check_digits("LUNA-000001") == check_digits("LUNA-000001")
    assert check_digits("LUNA-000001") != check_digits("LUNA-000002")
