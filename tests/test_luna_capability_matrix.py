"""اختبارات مصفوفة القدرات: نواقص مرتبة، تصنيف مزدوج ممنوع، وأحكام."""

import pytest

from modules.core.luna_capability_matrix import (
    CapabilityError,
    CapabilityMatrix,
    ComponentSpec,
    Environment,
    evaluate,
    render_matrix,
)


def _spec(key="worker", required=("fs", "net"), optional=("gpu",)):
    return ComponentSpec(key=key, required=frozenset(required), optional=frozenset(optional))


def _env(provides=("fs", "net"), versions=None):
    return Environment(provides=frozenset(provides), versions=versions or {})


# -- التحقق -------------------------------------------------------------------

def test_spec_and_env_validation_codes():
    with pytest.raises(CapabilityError) as twice:
        ComponentSpec(key="k", required=frozenset(["fs"]), optional=frozenset(["fs"]))
    assert twice.value.code == "cap_classified_twice"
    with pytest.raises(CapabilityError) as empty_cap:
        ComponentSpec(key="k", required=frozenset(["  "]))
    assert empty_cap.value.code == "required_invalid"
    with pytest.raises(CapabilityError) as bad_key:
        ComponentSpec(key="  ", required=frozenset(["fs"]))
    assert bad_key.value.code == "key_invalid"
    with pytest.raises(CapabilityError) as bad_version:
        _env(versions={"fs": "  "})
    assert bad_version.value.code == "versions_invalid"
    with pytest.raises(CapabilityError) as not_frozen:
        evaluate("nope", _env())  # type: ignore[arg-type]
    assert not_frozen.value.code == "spec_invalid"


# -- التقييم ------------------------------------------------------------------

def test_ready_with_optional_grants():
    verdict = evaluate(_spec(), _env(provides=("fs", "net", "gpu")))
    assert verdict.ready
    assert verdict.missing_required == ()
    assert verdict.granted_optional == ("gpu",)
    assert verdict.blocked_because is None


def test_blocked_reports_missing_sorted():
    verdict = evaluate(_spec(required=("net", "fs", "clock")), _env(provides=("fs",)))
    assert not verdict.ready
    assert verdict.missing_required == ("clock", "net")  # ترتيب حتمي
    assert verdict.blocked_because == "missing:clock,net"
    assert verdict.granted_optional == ()


def test_environment_change_flips_verdict():
    matrix = CapabilityMatrix(_env(provides=("fs",)))
    matrix.register(_spec(key="later"))
    assert matrix.blocked_keys() == ("later",)
    upgraded = CapabilityMatrix(_env(provides=("fs", "net")))
    upgraded.register(_spec(key="later"))
    assert upgraded.blocked_keys() == ()


# -- المصفوفة -----------------------------------------------------------------

def test_matrix_register_duplicate_and_cap():
    matrix = CapabilityMatrix(_env())
    matrix.register(_spec(key="one"))
    with pytest.raises(CapabilityError) as err:
        matrix.register(_spec(key="one"))
    assert err.value.code == "key_duplicate"
    assert len(matrix) == 1
    full = CapabilityMatrix(_env())
    with pytest.raises(CapabilityError) as capacity:
        for index in range(201):
            full.register(_spec(key="c{}".format(index)))
    assert capacity.value.code == "capacity_full"


def test_evaluate_all_sorted_and_blocked_keys():
    matrix = CapabilityMatrix(_env(provides=("fs",)))
    matrix.register(_spec(key="zeta", required=("net",)))
    matrix.register(_spec(key="alpha", required=("fs",)))
    verdicts = matrix.evaluate_all()
    assert [verdict.key for verdict in verdicts] == ["alpha", "zeta"]
    assert matrix.blocked_keys() == ("zeta",)


# -- العرض الحتمي -------------------------------------------------------------

def test_render_matrix_deterministic_arabic():
    matrix = CapabilityMatrix(_env(provides=("fs",)))
    matrix.register(_spec(key="reader", required=("fs",), optional=()))
    matrix.register(_spec(key="sender", required=("net",), optional=()))
    once = render_matrix(matrix)
    assert once == render_matrix(matrix)
    assert once.startswith("مصفوفة القدرات — مكوّنات: 2 | جاهزة: 1")
    assert "- reader: جاهز" in once
    assert "- sender: غير جاهز (missing:net)" in once
    with pytest.raises(CapabilityError):
        render_matrix("nope")  # type: ignore[arg-type]
