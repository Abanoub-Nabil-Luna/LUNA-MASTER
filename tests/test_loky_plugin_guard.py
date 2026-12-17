"""اختبارات حارس الإضافات (النظام 25): المخطط، الصلاحيات، الأصل، البصمات، والاكتشاف المحلي."""

import hashlib
import json

from modules.core.loky_plugin_guard import (
    PERMISSION_CATALOG,
    GuardConfig,
    admit_plugin,
    evaluate_manifest,
    load_manifest,
    scan_local_plugins,
    summarize_plugin,
    verify_package,
)

_BLOB = b"print('hi')\n"


def _manifest(**overrides):
    base = {
        "name": "demo.plugin",
        "version": "1.2.0",
        "api_version": 1,
        "permissions": ["ui_panel"],
        "origin": "trusted-lab",
        "entry_point": "main.py",
        "display_name_ar": "إضافة تجريبية",
        "description_ar": "وصف قصير",
        "integrity": {
            "algorithm": "sha256",
            "files": {"main.py": hashlib.sha256(_BLOB).hexdigest()},
        },
    }
    base.update(overrides)
    return base


def _config(**overrides):
    defaults = dict(trusted_origins=frozenset({"trusted-lab"}))
    defaults.update(overrides)
    return GuardConfig(**defaults)


def _files():
    return {"main.py": _BLOB}


def test_valid_manifest_passes_all_stages():
    result = admit_plugin(json.dumps(_manifest()), _files(), _config())
    assert result.allowed is True
    assert result.manifest_decision.reasons == ("ok",)
    assert result.package_decision.reasons == ("ok",)
    assert result.manifest_decision.max_observed_risk == "read"
    assert result.manifest_decision.permissions == ("ui_panel",)


def test_unknown_permission_is_denied():
    decision = evaluate_manifest(_manifest(permissions=["make_coffee"]), _config())
    assert decision.allowed is False
    assert "unknown_permission:make_coffee" in decision.reasons


def test_permission_outside_config_allowlist_is_denied():
    decision = evaluate_manifest(
        _manifest(permissions=["network_fetch"]),
        _config(allowed_permissions=frozenset({"ui_panel"})),
    )
    assert decision.allowed is False
    assert "permission_not_allowed:network_fetch" in decision.reasons


def test_risk_above_policy_is_denied():
    decision = evaluate_manifest(
        _manifest(permissions=["automation_run"]),
        _config(max_risk="read"),
    )
    assert decision.allowed is False
    assert decision.reasons == ("risk_above_policy:critical",)


def test_invalid_name_version_and_api_are_all_reported():
    decision = evaluate_manifest(
        _manifest(name="Bad Name", version="v1", api_version=2),
        _config(),
    )
    assert decision.allowed is False
    assert "invalid_field:name" in decision.reasons
    assert "invalid_field:version" in decision.reasons
    assert "unsupported_api_version" in decision.reasons


def test_untrusted_origin_is_denied():
    decision = evaluate_manifest(_manifest(origin="evil-source"), _config())
    assert decision.allowed is False
    assert "origin_untrusted" in decision.reasons


def test_unsafe_entry_points_are_denied():
    unsafe = ("/abs/main.py", "a/../main.py", "run.sh", "pkg/.hidden.py", "")
    for entry in unsafe:
        decision = evaluate_manifest(_manifest(entry_point=entry), _config())
        assert decision.allowed is False, entry
        assert "unsafe_entry_point" in decision.reasons


def test_empty_permissions_list_is_denied():
    decision = evaluate_manifest(_manifest(permissions=[]), _config())
    assert decision.allowed is False
    assert "invalid_field:permissions" in decision.reasons


def test_manifest_load_rejections():
    tiny = _config(max_manifest_bytes=16)
    manifest, error = load_manifest(json.dumps(_manifest()), tiny)
    assert manifest is None and error == "manifest_too_large"

    manifest, error = load_manifest(b"{not json", _config())
    assert manifest is None and error == "manifest_invalid_json"

    manifest, error = load_manifest(b"[1, 2]", _config())
    assert manifest is None and error == "manifest_not_object"

    manifest, error = load_manifest(123, _config())
    assert manifest is None and error == "manifest_not_bytes"


def test_digest_mismatch_is_detected():
    result = admit_plugin(json.dumps(_manifest()), {"main.py": b"tampered"}, _config())
    assert result.allowed is False
    assert "digest_mismatch:main.py" in result.reasons


def test_missing_and_unlisted_package_files_are_denied():
    missing = verify_package({}, _manifest(), _config())
    assert missing.allowed is False and "missing_file:main.py" in missing.reasons

    extra_files = {"main.py": _BLOB, "extra.py": b"x = 1\n"}
    extra = verify_package(extra_files, _manifest(), _config())
    assert extra.allowed is False and "unlisted_file:extra.py" in extra.reasons


def test_package_bounds_are_enforced():
    files = {"main.py": _BLOB, "b.py": _BLOB}
    decision = verify_package(
        files,
        _manifest(integrity={"algorithm": "sha256", "files": {p: hashlib.sha256(_BLOB).hexdigest() for p in files}}),
        _config(max_package_files=1),
    )
    assert decision.allowed is False and decision.reasons == ("too_many_files",)

    decision = verify_package(
        {"main.py": b"x" * 64},
        _manifest(integrity={"algorithm": "sha256", "files": {"main.py": hashlib.sha256(b"x" * 64).hexdigest()}}),
        _config(max_package_bytes=32),
    )
    assert decision.allowed is False and decision.reasons == ("package_too_large",)


def test_unsafe_path_inside_package_is_denied():
    decision = verify_package({"../evil.py": b"x"}, _manifest(), _config())
    assert decision.allowed is False
    assert decision.reasons[0].startswith("unsafe_path_in_package:")


def test_integrity_can_be_relaxed_only_by_policy():
    manifest = _manifest()
    del manifest["integrity"]
    files = {"main.py": b"anything"}
    strict = verify_package(files, manifest, _config())
    assert strict.allowed is False and "integrity_missing" in strict.reasons

    relaxed = verify_package(files, manifest, _config(require_integrity=False))
    assert relaxed.allowed is True


def test_scan_local_plugins_filters_denied_and_returns_safe_metadata(tmp_path):
    _make_plugin_dir(tmp_path, "good", _BLOB)
    _make_plugin_dir(tmp_path, "bad-digest", b"tampered")
    (tmp_path / "not-a-dir.txt").write_text("x", encoding="utf-8")
    (tmp_path / "no-manifest").mkdir()

    allowed, denied = scan_local_plugins(tmp_path, _config())

    assert [item["directory"] for item in allowed] == ["good"]
    meta = allowed[0]
    assert meta["name"] == "demo.plugin"
    assert meta["risk"] == "read"
    assert meta["permissions"] == ("ui_panel",)

    by_dir = {item["directory"]: item["reasons"] for item in denied}
    assert "digest_mismatch:main.py" in by_dir["bad-digest"]
    assert by_dir["no-manifest"] == ("manifest_missing",)
    assert "not-a-dir.txt" not in by_dir


def test_scan_limit_is_recorded_once(tmp_path):
    _make_plugin_dir(tmp_path, "one", _BLOB)
    _make_plugin_dir(tmp_path, "two", _BLOB)

    allowed, denied = scan_local_plugins(tmp_path, _config(max_scan_dirs=1))

    assert len(allowed) == 1
    assert denied == [{"directory": "*", "reasons": ("scan_limit_reached",)}]


def test_summarize_plugin_is_a_safe_projection():
    summary = summarize_plugin(_manifest())
    assert set(summary) == {
        "name",
        "version",
        "origin",
        "permissions",
        "risk",
        "display_name_ar",
        "description_ar",
    }
    assert summary["permissions"] == ("ui_panel",)
    assert summary["risk"] == "read"


def test_permission_catalog_uses_known_risk_classes():
    allowed_classes = {"read", "write", "network", "critical"}
    for permission, risk in PERMISSION_CATALOG.items():
        assert risk in allowed_classes, permission


def _make_plugin_dir(root, name, blob):
    plugin_dir = root / name
    plugin_dir.mkdir()
    manifest = _manifest()
    manifest["integrity"]["files"]["main.py"] = hashlib.sha256(blob).hexdigest()
    (plugin_dir / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    (plugin_dir / "main.py").write_bytes(blob)
    return plugin_dir

