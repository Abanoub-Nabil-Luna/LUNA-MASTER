# -*- coding: utf-8 -*-
"""اختبارات سياسة ثقة الحزم — نظام #6 (security_governance).

تغطي: بناء الأصول والسياسات بتحقق صارم، قرار القبول/الرفض المفروض،
مطابقة الادعاء بهوية التوقيع المثبتة، تثبيت البصمة، وصياغة الأسباب العربية.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _candidate in (
    str(ROOT),
    str(ROOT / "modules"),
    str(ROOT / "modules" / "core"),
    str(ROOT / "modules" / "core" / "integrations"),
):
    if _candidate not in sys.path:
        sys.path.insert(0, _candidate)

from modules.core.integrations.loky_trust_policy import (  # noqa: E402
    DEFAULT_WORKFLOW_PATHS,
    ORIGIN_GITHUB_RELEASE,
    ORIGIN_LOCAL_FOLDER,
    ORIGIN_UNKNOWN,
    PackageOrigin,
    TrustPolicy,
    TrustPolicyError,
    TrustPolicyViolation,
    decision_from_signature,
    evaluate_package_trust,
    origin_from_mapping,
    policy_from_mapping,
)

REPOSITORY = "example-org/veio-plugins"
WORKFLOW_NAME = "release"
WORKFLOW_PATH = ".github/workflows/release.yml"
WORKFLOW_REF = "refs/tags/v1.2.3"
ARCHIVE_SHA = "a" * 64
OTHER_SHA = "b" * 64


def _verification(
    repository: str = REPOSITORY,
    workflow_name: str = WORKFLOW_NAME,
    workflow_path: str = WORKFLOW_PATH,
    workflow_ref: str = WORKFLOW_REF,
) -> dict:
    """نتيجة تحقق Sigstore بنفس بنية SigstorePluginVerifier.verify."""
    return {
        "verified": True,
        "method": "sigstore",
        "archive_sha256": ARCHIVE_SHA,
        "repository": repository,
        "workflow_name": workflow_name,
        "workflow_path": workflow_path,
        "workflow_ref": workflow_ref,
        "workflow_trigger": "release",
        "oidc_issuer": "https://token.actions.githubusercontent.com",
    }


def _policy(**overrides) -> TrustPolicy:
    base = {
        "allowed_repositories": (REPOSITORY,),
        "allowed_origin_kinds": (ORIGIN_GITHUB_RELEASE,),
        "allowed_workflow_paths": (WORKFLOW_PATH,),
        "require_signature": True,
        "require_release_tag": True,
        "pinned_archive_sha256": "",
    }
    base.update(overrides)
    return TrustPolicy(**base)


# --------------------------- بناء الأصول والسياسات ---------------------------

def test_package_origin_rejects_unknown_kind_value():
    with pytest.raises(TrustPolicyError):
        PackageOrigin(kind="ftp_server")


def test_policy_rejects_bad_repository_format():
    with pytest.raises(TrustPolicyError):
        _policy(allowed_repositories=("not-a-repo",))


def test_policy_rejects_unknown_origin_kind():
    with pytest.raises(TrustPolicyError):
        _policy(allowed_origin_kinds=(ORIGIN_UNKNOWN,))


def test_policy_rejects_empty_allowed_kinds():
    with pytest.raises(TrustPolicyError):
        _policy(allowed_origin_kinds=())


def test_policy_rejects_bad_workflow_path():
    with pytest.raises(TrustPolicyError):
        _policy(allowed_workflow_paths=("https://evil.example/run.yml",))


def test_policy_rejects_non_hex_pin():
    with pytest.raises(TrustPolicyError):
        _policy(pinned_archive_sha256="zz" * 32)


def test_policy_from_mapping_builds_strict_policy():
    policy = policy_from_mapping({
        "allowed_repositories": [REPOSITORY],
        "allowed_origin_kinds": [ORIGIN_GITHUB_RELEASE],
        "allowed_workflow_paths": [WORKFLOW_PATH],
        "require_signature": True,
        "require_release_tag": True,
    })
    assert policy.allowed_repositories == (REPOSITORY,)
    assert policy.allowed_workflow_paths == (WORKFLOW_PATH,)
    assert policy.require_signature is True


def test_policy_from_mapping_rejects_wrong_types():
    with pytest.raises(TrustPolicyError):
        policy_from_mapping({"allowed_repositories": 42})


def test_origin_from_mapping_defaults_to_unknown():
    assert origin_from_mapping(None).kind == ORIGIN_UNKNOWN
    assert origin_from_mapping({}).kind == ORIGIN_UNKNOWN
    built = origin_from_mapping({"kind": ORIGIN_LOCAL_FOLDER, "local_path": "C:/p"})
    assert built.kind == ORIGIN_LOCAL_FOLDER and built.local_path == "C:/p"


# ------------------------------- قرار القبول -------------------------------

def test_signed_release_from_allowed_repository_is_accepted():
    decision = evaluate_package_trust(
        origin=PackageOrigin.github_release(
            repository=REPOSITORY, workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH, workflow_ref=WORKFLOW_REF,
        ),
        policy=_policy(),
        signature_result=_verification(),
        archive_sha256=ARCHIVE_SHA,
    )
    assert decision.accepted is True
    assert decision.require_accepted() is decision
    assert decision.signature_repository == REPOSITORY


def test_repository_outside_allow_list_is_rejected():
    decision = decision_from_signature(_verification(repository="other-org/evil"), _policy())
    assert decision.accepted is False
    assert any("خارج القائمة المسموحة" in reason for reason in decision.reasons_ar)
    with pytest.raises(TrustPolicyViolation):
        decision.require_accepted()


def test_missing_signature_is_rejected_when_required():
    decision = decision_from_signature(None, _policy())
    assert decision.accepted is False
    assert any("التوقيع إلزامي" in reason for reason in decision.reasons_ar)


def test_unverified_signature_mapping_is_rejected():
    forged = _verification()
    forged["verified"] = False
    decision = decision_from_signature(forged, _policy())
    assert decision.accepted is False


def test_non_sigstore_method_is_rejected():
    forged = _verification()
    forged["method"] = "self-claimed"
    decision = decision_from_signature(forged, _policy())
    assert decision.accepted is False


def test_workflow_path_outside_policy_is_rejected():
    decision = decision_from_signature(
        _verification(workflow_path=".github/workflows/nightly.yml"), _policy()
    )
    assert decision.accepted is False
    assert any("workflow" in reason for reason in decision.reasons_ar)


def test_non_release_tag_ref_is_rejected():
    decision = decision_from_signature(_verification(workflow_ref="refs/heads/main"), _policy())
    assert decision.accepted is False
    assert any("refs/tags/" in reason for reason in decision.reasons_ar)


def test_claimed_origin_mismatching_signature_is_rejected():
    decision = evaluate_package_trust(
        origin=PackageOrigin.github_release(
            repository="other-org/evil", workflow_name=WORKFLOW_NAME,
            workflow_path=WORKFLOW_PATH, workflow_ref=WORKFLOW_REF,
        ),
        policy=_policy(),
        signature_result=_verification(),
    )
    assert decision.accepted is False
    assert any("لا يطابق هوية التوقيع" in reason for reason in decision.reasons_ar)


def test_unknown_origin_is_rejected_fail_closed():
    decision = evaluate_package_trust(origin=PackageOrigin.unknown(), policy=_policy())
    assert decision.accepted is False
    assert any("fail-closed" in reason for reason in decision.reasons_ar)


def test_local_folder_requires_signature_free_policy():
    strict = evaluate_package_trust(
        origin=PackageOrigin.local_folder("C:/plugins/demo"), policy=_policy()
    )
    assert strict.accepted is False
    permissive = _policy(
        require_signature=False,
        allowed_origin_kinds=(ORIGIN_LOCAL_FOLDER,),
        allowed_repositories=(),
    )
    allowed = evaluate_package_trust(
        origin=PackageOrigin.local_folder("C:/plugins/demo"), policy=permissive
    )
    assert allowed.accepted is True


def test_local_folder_with_empty_path_is_rejected():
    permissive = _policy(
        require_signature=False,
        allowed_origin_kinds=(ORIGIN_LOCAL_FOLDER,),
        allowed_repositories=(),
    )
    decision = evaluate_package_trust(
        origin=PackageOrigin.local_folder("   "), policy=permissive
    )
    assert decision.accepted is False
    assert any("مسار المجلد المحلي فارغ" in reason for reason in decision.reasons_ar)


# ------------------------------ تثبيت البصمة -------------------------------

def test_pinned_archive_mismatch_is_rejected():
    decision = decision_from_signature(
        _verification(), _policy(pinned_archive_sha256=OTHER_SHA),
        archive_sha256=ARCHIVE_SHA,
    )
    assert decision.accepted is False
    assert any("لا تطابق البصمة المثبتة" in reason for reason in decision.reasons_ar)


def test_pinned_policy_without_archive_is_rejected():
    decision = decision_from_signature(_verification(), _policy(pinned_archive_sha256=OTHER_SHA))
    assert decision.accepted is False
    assert any("لم تُقدَّم أي بصمة" in reason for reason in decision.reasons_ar)


def test_pinned_archive_match_is_accepted():
    decision = decision_from_signature(
        _verification(), _policy(pinned_archive_sha256=ARCHIVE_SHA),
        archive_sha256=ARCHIVE_SHA,
    )
    assert decision.accepted is True


# -------------------------------- واجهات القرار ------------------------------

def test_decision_to_dict_exposes_checks_and_reasons():
    decision = decision_from_signature(None, _policy())
    payload = decision.to_dict()
    assert payload["accepted"] is False
    assert payload["reasons_ar"] == list(decision.reasons_ar)
    assert payload["checks"] and all("name" in check for check in payload["checks"])


def test_violation_message_joins_arabic_reasons():
    decision = decision_from_signature(None, _policy())
    with pytest.raises(TrustPolicyViolation) as excinfo:
        decision.require_accepted()
    assert "رُفضت الحزمة قبل التثبيت" in str(excinfo.value)


def test_default_policy_has_sane_strict_defaults():
    policy = TrustPolicy()
    assert policy.require_signature is True
    assert policy.require_release_tag is True
    assert policy.allowed_workflow_paths == DEFAULT_WORKFLOW_PATHS
    assert ORIGIN_GITHUB_RELEASE in policy.allowed_origin_kinds
