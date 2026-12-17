# -*- coding: utf-8 -*-
"""اختبارات حارس الإضافات قبل التحميل — نظام #25.

تغطي: شرعية الصلاحيات المعلنة ضد العقد المركزي، احتواؤها في سياسة الحارس،
أصل الحزمة والتوقيع عبر loky_trust_policy، هوية الحزمة بعقود runtime،
الاكتشاف المحلي المُحرَّس فوق scan_local_plugin_folders، وفاحص المهارات.
كل شيء حتمي بلا شبكة ولا ملفات حقيقية للإضافات.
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

from loky_plugin_runtime import PLUGIN_ID_RE, VERSION_RE  # noqa: E402
from modules.core.integrations.loky_extension_guard import (  # noqa: E402
    ExtensionBlockedError,
    ExtensionGuard,
    ExtensionGuardPolicy,
)
from modules.core.integrations.loky_trust_policy import (  # noqa: E402
    ORIGIN_GITHUB_RELEASE,
    ORIGIN_LOCAL_FOLDER,
    ORIGIN_UNKNOWN,
    PackageOrigin,
)

REPOSITORY = "example-org/veio-plugins"
WORKFLOW_PATH = ".github/workflows/release.yml"
WORKFLOW_REF = "refs/tags/v1.2.3"

LEVELS = ("none", "fs_read", "fs_write", "network", "plugin_execute", "shell")


def _contracts_ok():
    return (PLUGIN_ID_RE, VERSION_RE)


def _contracts_missing():
    return None


def _signature(repository: str = REPOSITORY) -> dict:
    return {
        "verified": True,
        "method": "sigstore",
        "archive_sha256": "a" * 64,
        "repository": repository,
        "workflow_name": "release",
        "workflow_path": WORKFLOW_PATH,
        "workflow_ref": WORKFLOW_REF,
        "workflow_trigger": "release",
        "oidc_issuer": "https://token.actions.githubusercontent.com",
    }


def _policy(**overrides) -> ExtensionGuardPolicy:
    base = {
        "allowed_permissions": ("plugin_execute",),
        "allowed_capabilities": (),
        "allow_local_folder": True,
        "allowed_repositories": (REPOSITORY,),
        "require_signature_for_remote": True,
        "allowed_workflow_paths": (WORKFLOW_PATH,),
        "block_on_skill_risk_score": 50,
    }
    base.update(overrides)
    return ExtensionGuardPolicy(**base)


def _guard(**overrides) -> ExtensionGuard:
    params = {
        "permission_levels": LEVELS,
        "contracts_loader": _contracts_ok,
        "permissions_loader": lambda: LEVELS,
        "skill_scanner": None,
    }
    params.update(overrides)
    return ExtensionGuard(**params)


def _clean_manifest() -> dict:
    return {"id": "com.example.echo", "version": "1.2.3", "name": "Echo"}


def _local_guard_decision(**policy_overrides):
    guard = _guard(policy=_policy(**policy_overrides))
    return guard.guard_manifest(
        manifest=_clean_manifest(), origin=PackageOrigin.local_folder("C:/plugins/com.example.echo")
    )


# ------------------------------ الهوية والصلاحيات ------------------------------

def test_clean_local_extension_is_allowed_with_default_policy():
    decision = _local_guard_decision()
    assert decision.allowed is True
    assert decision.require_allowed() is decision
    assert decision.effective_permissions == ("plugin_execute",)


def test_unknown_capability_is_rejected_fail_closed():
    decision = _local_guard_decision(allowed_capabilities=())
    manifest = {"id": "com.example.echo", "version": "1.2.3", "capabilities": ["gpu"]}
    guard = _guard(policy=_policy())
    decision = guard.guard_manifest(
        manifest=manifest, origin=PackageOrigin.local_folder("C:/plugins/x")
    )
    assert decision.allowed is False
    assert any("قدرات غير معروفة" in reason and "gpu" in reason for reason in decision.reasons_ar)


def test_known_capability_requires_plugin_execute_and_policy_allows_it():
    guard = _guard(policy=_policy(allowed_capabilities=("wasm",)))
    decision = guard.guard_manifest(
        manifest={"id": "com.example.echo", "version": "1.0.0", "capabilities": ["wasm"]},
        origin=PackageOrigin.local_folder("C:/plugins/x"),
    )
    assert decision.allowed is True
    assert decision.effective_permissions == ("plugin_execute",)


def test_permission_outside_policy_is_rejected():
    decision = _local_guard_decision(allowed_permissions=("plugin_execute", "fs_read"))
    manifest = {"id": "com.example.echo", "version": "1.0.0", "permissions": ["network"]}
    guard = _guard(policy=_policy(allowed_permissions=("plugin_execute", "fs_read")))
    decision = guard.guard_manifest(
        manifest=manifest, origin=PackageOrigin.local_folder("C:/plugins/x")
    )
    assert decision.allowed is False
    assert any("خارج ما تسمح به سياسة الحارس" in reason and "network" in reason
               for reason in decision.reasons_ar)


def test_invalid_identity_is_rejected():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest={"id": "Bad_Id!", "version": "1.0.0"},
        origin=PackageOrigin.local_folder("C:/plugins/x"),
    )
    assert decision.allowed is False
    assert any("معرّف الإضافة" in reason for reason in decision.reasons_ar)
    decision2 = guard.guard_manifest(
        manifest={"id": "com.example.echo", "version": "1.2"},
        origin=PackageOrigin.local_folder("C:/plugins/x"),
    )
    assert decision2.allowed is False
    assert any("العقد الدلالي" in reason for reason in decision2.reasons_ar)


def test_missing_contracts_fail_closed():
    guard = _guard(contracts_loader=_contracts_missing)
    decision = guard.guard_manifest(
        manifest=_clean_manifest(), origin=PackageOrigin.local_folder("C:/plugins/x")
    )
    assert decision.allowed is False
    assert any("fail-closed" in reason for reason in decision.reasons_ar)


def test_missing_permission_levels_fail_closed():
    guard = _guard(permissions_loader=lambda: None)
    decision = guard.guard_manifest(
        manifest=_clean_manifest(), origin=PackageOrigin.local_folder("C:/plugins/x")
    )
    assert decision.allowed is False
    assert any("مستويات الصلاحيات المركزية" in reason for reason in decision.reasons_ar)


def test_non_mapping_manifest_is_rejected():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest="not-a-mapping", origin=PackageOrigin.local_folder("C:/plugins/x")
    )
    assert decision.allowed is False
    assert any("manifest" in reason for reason in decision.reasons_ar)


def test_source_hash_pin_mismatch_is_rejected():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest=_clean_manifest(),
        origin=PackageOrigin.local_folder("C:/plugins/x"),
        source_sha256="a" * 64,
        expected_source_sha256="b" * 64,
    )
    assert decision.allowed is False
    assert any("لا تطابق البصمة المراجعة" in reason for reason in decision.reasons_ar)


# ------------------------------ الأصل والتوقيع ------------------------------

def test_remote_without_signature_is_rejected():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest=_clean_manifest(),
        origin=PackageOrigin.github_release(
            repository=REPOSITORY, workflow_name="release",
            workflow_path=WORKFLOW_PATH, workflow_ref=WORKFLOW_REF,
        ),
        signature_result=None,
    )
    assert decision.allowed is False
    assert any("التوقيع" in reason for reason in decision.reasons_ar)


def test_remote_with_valid_signature_from_allowed_repo_is_allowed():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest=_clean_manifest(),
        origin=PackageOrigin.github_release(
            repository=REPOSITORY, workflow_name="release",
            workflow_path=WORKFLOW_PATH, workflow_ref=WORKFLOW_REF,
        ),
        signature_result=_signature(),
    )
    assert decision.allowed is True
    assert decision.origin_kind == ORIGIN_GITHUB_RELEASE


def test_remote_from_unlisted_repository_is_rejected():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest=_clean_manifest(),
        origin=PackageOrigin.github_release(
            repository=REPOSITORY, workflow_name="release",
            workflow_path=WORKFLOW_PATH, workflow_ref=WORKFLOW_REF,
        ),
        signature_result=_signature(repository="other-org/evil"),
    )
    assert decision.allowed is False
    assert any("خارج القائمة" in reason for reason in decision.reasons_ar)


def test_unknown_origin_is_rejected():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest=_clean_manifest(), origin=PackageOrigin.unknown(url="https://files.example/x.zip")
    )
    assert decision.allowed is False


def test_local_folder_disallowed_by_policy_is_rejected():
    decision = _local_guard_decision(allow_local_folder=False)
    assert decision.allowed is False
    assert any("غير مسموح في السياسة" in reason for reason in decision.reasons_ar)


# ------------------------------ الاكتشاف المُحرَّس ------------------------------

def _fake_discovery_result() -> dict:
    return {
        "discovered": [
            {"id": "com.example.echo", "version": "1.2.3", "name": "Echo", "path": "C:/p/echo"},
            {"id": "com.example.bad", "version": "1.0.0", "name": "Bad", "path": "C:/p/bad",
             "capabilities": ["gpu"]},
        ],
        "skipped": [{"path": "C:/p/broken", "reason": "manifest غير صالح"}],
    }


def test_guarded_local_discovery_annotates_allowed_and_blocked():
    seen: dict = {}

    def discovery(folders, *, runtime=None, plugins_root=None):
        seen["folders"] = list(folders)
        seen["runtime"] = runtime
        seen["plugins_root"] = plugins_root
        return _fake_discovery_result()

    guard = _guard(discovery_fn=discovery)
    marker = object()
    outcome = guard.guard_local_discovery(["C:/p"], runtime=marker, plugins_root="root")
    assert seen["folders"] == ["C:/p"] and seen["runtime"] is marker
    assert len(outcome["allowed"]) == 1
    assert outcome["allowed"][0]["item"]["id"] == "com.example.echo"
    assert outcome["allowed"][0]["guard"]["allowed"] is True
    assert len(outcome["blocked"]) == 1
    assert "gpu" in outcome["blocked"][0]["reasons_ar"][0]
    assert outcome["skipped"] == _fake_discovery_result()["skipped"]


def test_guarded_local_discovery_wraps_missing_discovery_module():
    def broken_discovery(folders, **kwargs):
        raise RuntimeError("no ui here")

    guard = _guard(discovery_fn=broken_discovery)
    with pytest.raises(Exception):
        guard.guard_local_discovery(["C:/p"])


def test_require_installable_raises_with_arabic_reasons():
    guard = _guard()
    decision = guard.guard_manifest(
        manifest={"id": "com.example.echo", "version": "1.0.0", "capabilities": ["shell"]},
        origin=PackageOrigin.local_folder("C:/plugins/x"),
    )
    with pytest.raises(ExtensionBlockedError) as excinfo:
        guard.require_installable(decision)
    assert "رُفضت الإضافة قبل التحميل" in str(excinfo.value)


# ------------------------------ فاحص المهارات ------------------------------

def _scanner_report(risk: int, severities: tuple = ()):
    def scanner(directory):
        return {
            "risk_score": risk,
            "findings": [{"severity": s, "rule_id": "R", "file": "SKILL.md", "description": "d"}
                         for s in severities],
        }
    return scanner


def test_skill_directory_within_risk_limit_is_allowed():
    guard = _guard(skill_scanner=_scanner_report(12))
    decision = guard.guard_skill_directory(
        directory="C:/skills/nice", origin=PackageOrigin.local_folder("C:/skills/nice")
    )
    assert decision.allowed is True


def test_skill_directory_over_risk_limit_is_blocked():
    guard = _guard(skill_scanner=_scanner_report(70))
    decision = guard.guard_skill_directory(
        directory="C:/skills/risky", origin=PackageOrigin.local_folder("C:/skills/risky")
    )
    assert decision.allowed is False
    assert any("تجاوزت الحد المسموح" in reason for reason in decision.reasons_ar)


def test_skill_directory_with_critical_finding_is_blocked():
    guard = _guard(skill_scanner=_scanner_report(10, severities=("critical",)))
    decision = guard.guard_skill_directory(
        directory="C:/skills/critical", origin=PackageOrigin.local_folder("C:/skills/critical")
    )
    assert decision.allowed is False
    assert any("مؤشرات حرجة" in reason for reason in decision.reasons_ar)


def test_skill_scanner_failure_blocks_instead_of_passing():
    def broken(directory):
        raise OSError("disk error")

    guard = _guard(skill_scanner=broken)
    decision = guard.guard_skill_directory(
        directory="C:/skills/x", origin=PackageOrigin.local_folder("C:/skills/x")
    )
    assert decision.allowed is False
    assert any("فشل الفحص القرائي" in reason for reason in decision.reasons_ar)


def test_missing_skill_scanner_blocks_fail_closed():
    guard = _guard(skill_scanner=None, contracts_loader=_contracts_ok,
                   permissions_loader=lambda: LEVELS)
    object.__setattr__(guard, "_skill_scanner", None)
    guard2 = ExtensionGuard(
        policy=_policy(),
        permission_levels=LEVELS,
        contracts_loader=_contracts_ok,
        permissions_loader=lambda: LEVELS,
        skill_scanner=None,
    )
    # محاكاة غياب الفاحص: مُحمِّل مخصص يرجع None
    import modules.core.integrations.loky_extension_guard as guard_module
    original = guard_module._default_skill_scanner
    guard_module._default_skill_scanner = lambda: None
    try:
        decision = guard2.guard_skill_directory(
            directory="C:/skills/x", origin=PackageOrigin.local_folder("C:/skills/x")
        )
        assert decision.allowed is False
        assert any("fail-closed" in reason for reason in decision.reasons_ar)
    finally:
        guard_module._default_skill_scanner = original


def test_policy_to_dict_exposes_limits():
    payload = _policy().to_dict()
    assert payload["allowed_permissions"] == ["plugin_execute"]
    assert payload["allow_local_folder"] is True
    assert payload["require_signature_for_remote"] is True
