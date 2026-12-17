"""اختبارات مدقق البنية: عمق، عقد، مفاتيح، نصوص، ومسارات دقيقة."""

import pytest

from modules.core.luna_structure_validator import (
    StructureError,
    StructureLimits,
    max_depth_of,
    node_count,
    validate_structure,
)


# -- الحدود -------------------------------------------------------------------

def test_limits_validation_codes():
    with pytest.raises(StructureError) as bad_depth:
        StructureLimits(max_depth=0)
    assert bad_depth.value.code == "max_depth_invalid"
    with pytest.raises(StructureError) as huge_nodes:
        StructureLimits(max_nodes=200_000)
    assert huge_nodes.value.code == "max_nodes_invalid"
    with pytest.raises(StructureError) as bad_flag:
        StructureLimits(reject_control_chars="نعم")  # type: ignore[arg-type]
    assert bad_flag.value.code == "reject_flag_invalid"


# -- الفحص --------------------------------------------------------------------

def test_clean_structure_passes():
    data = {"أ": {"ب": [1, 2, "نص", None, True]}, "ج": 3.5}
    assert validate_structure(data) == ()
    assert node_count(data) == 9
    assert max_depth_of(data) == 3


def test_depth_exceeded_reports_path():
    deep = {"أ": {"ب": {"ج": {"د": {}}}}}
    limits = StructureLimits(max_depth=3)
    issues = validate_structure(deep, limits)
    assert issues == ("depth_exceeded:أ.ب.ج",)


def test_too_many_nodes_stops_walk():
    big_list = list(range(50))
    limits = StructureLimits(max_nodes=10)
    issues = validate_structure(big_list, limits)
    assert issues == ("too_many_nodes:",)


def test_key_rules_reported_with_path():
    data = {"سليم": 1, "مفتاح خاطئ": 2, "": 3}
    issues = validate_structure(data)
    assert any(issue.startswith("key_invalid:.مفتاح خاطئ") for issue in issues)
    assert any(issue.startswith("key_invalid:.") and issue.endswith(":") is False for issue in issues)
    # المفتاح الفارغ يُرصد أيضًا.
    assert any("key_invalid" in issue for issue in issues)


def test_string_limits_and_control_chars():
    data = {"طويل": "س" * 100}
    issues = validate_structure(data, StructureLimits(max_string=10))
    assert issues == ("string_too_long:طويل",)
    control = {"حقن": "نص\x00مضمن"}
    assert validate_structure(control) == ("control_chars:حقن",)
    permissive = validate_structure(control, StructureLimits(reject_control_chars=False))
    assert permissive == ()


def test_unsupported_type_reported():
    class Opaque:
        pass
    issues = validate_structure({"شيء": Opaque()})
    assert issues[0].startswith("unsupported_type:شيء:Opaque")


# -- العدّ --------------------------------------------------------------------

def test_node_count_and_depth_edge_cases():
    assert node_count(None) == 1
    assert node_count([]) == 1
    assert node_count({}) == 1
    assert max_depth_of({}) == 1
    assert max_depth_of([[[[1]]]]) == 5
    nested = {"أ": [1, {"ب": 2}]}
    assert node_count(nested) == 6
    assert max_depth_of(nested) == 3


def test_limits_type_rejected():
    with pytest.raises(StructureError) as wrong_type:
        validate_structure({}, "حدود")  # type: ignore[arg-type]
    assert wrong_type.value.code == "limits_invalid"
