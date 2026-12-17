"""اختبارات اكتشاف الإضافات: تحقق البيانات، الفحص المتسامح، والفهرس المقيد."""

import json

import pytest

from modules.core.luna_extension_discovery import (
    DiscoveryError,
    DiscoveryIndex,
    ScanReport,
    check_host_compatibility,
    render_scan,
    scan,
)


def _raw(**overrides):
    base = {
        "extension_id": "word-count",
        "name": "عداد الكلمات",
        "version": "1.2.3",
        "permissions": ["read_files"],
        "entrypoint": "ext/word_count.py",
    }
    base.update(overrides)
    return json.dumps(base, ensure_ascii=False)


def _valid_manifest():
    report = scan([("ext/manifest.json", _raw())])
    assert len(report.manifests) == 1 and not report.issues
    return report.manifests[0]


# -- تحليل البيانات ------------------------------------------------------------

def test_valid_manifest_parses_with_defaults():
    manifest = _valid_manifest()
    assert manifest.extension_id == "word-count"
    assert manifest.min_host_version == "*"
    assert manifest.content_digest is None
    assert manifest.risky_permissions == ()


def test_malformed_files_become_issues_not_exceptions():
    cases = [
        ("{broken", "manifest_not_json"),
        ("[]", "manifest_not_object"),
        ("", "manifest_empty"),
        (json.dumps({"extension_id": "x"}), "manifest_missing_keys"),
        (json.dumps(dict(json.loads(_raw()), extra=1)), "manifest_extra_keys"),
    ]
    report = scan([("p{}".format(index), raw) for index, (raw, _) in enumerate(cases)])
    codes = [issue.code for issue in report.issues]
    for _, expected in cases:
        assert expected in codes
    assert not report.manifests


def test_schema_field_validation_paths():
    bad_versions = [
        (_raw(version="1.2"), "version_invalid"),
        (_raw(permissions=["telepathy"]), "permission_unknown"),
        (_raw(permissions=["read_files", "read_files"]), "permission_duplicate"),
        (_raw(entrypoint="../escape.py"), "entrypoint_invalid"),
        (_raw(entrypoint="/abs/path.py"), "entrypoint_invalid"),
        (_raw(min_host_version="1.0"), "min_host_version_invalid"),
        (_raw(content_digest="XYZ"), "digest_invalid"),
        (_raw(extension_id="BAD ID"), "extension_id_invalid"),
    ]
    report = scan([("p{}".format(index), raw) for index, (raw, _) in enumerate(bad_versions)])
    codes = [issue.code for issue in report.issues]
    for _, expected in bad_versions:
        assert expected in codes, expected


def test_risky_permissions_flagged():
    manifest = scan([("p", _raw(permissions=["shell", "network"]))]).manifests[0]
    assert manifest.risky_permissions == ("shell", "network")  # ترتيب الإعلان يُحفظ


def test_duplicate_id_conflict_documented():
    report = scan([("a.json", _raw()), ("b.json", _raw(version="2.0.0"))])
    assert len(report.manifests) == 1
    assert report.issues[0].code == "extension_id_conflict"
    assert "a.json" in report.issues[0].detail


def test_scan_input_validation_and_determinism():
    with pytest.raises(DiscoveryError) as not_list:
        scan("nope")
    assert not_list.value.reason == "entries_not_list"
    report = scan([("?", 5)])  # type: ignore[list-item]
    assert report.issues[0].code == "entry_not_pair"
    # الحتمية: نفس المدخلات نفس التقرير.
    entries = [("b.json", _raw()), ("a.json", _raw(extension_id="alpha-sort"))]
    one = scan(entries)
    two = scan(list(reversed(entries)))
    assert [m.extension_id for m in one.manifests] == [m.extension_id for m in two.manifests]
    assert [(i.path, i.code) for i in one.issues] == [(i.path, i.code) for i in two.issues]


# -- الفهرس -------------------------------------------------------------------

def _index_with(**kwargs):
    index = DiscoveryIndex(**kwargs)
    report = scan([
        ("a.json", _raw(content_digest="a" * 64)),
        ("b.json", _raw(extension_id="risky-ext", permissions=["shell"], content_digest="b" * 64)),
        ("c.json", _raw(extension_id="no-digest")),
    ])
    index.ingest(report)
    return index


def test_ingest_and_enable_requires_digest():
    index = _index_with()
    assert index.size == 3
    # بلا بصمة: التفعيل مرفوض (فشل مغلق — يد الحارس).
    with pytest.raises(DiscoveryError) as no_digest:
        index.enable("no-digest")
    assert no_digest.value.reason == "digest_required_to_enable"
    assert index.enable("word-count") is True
    assert index.is_enabled("word-count") is True
    index.disable("word-count")
    assert index.is_enabled("word-count") is False


def test_risky_enabled_review_list():
    index = _index_with()
    assert index.risky_enabled() == ()
    index.enable("risky-ext")
    assert index.risky_enabled() == ("risky-ext",)


def test_unknown_and_duplicate_ingest():
    index = _index_with()
    with pytest.raises(DiscoveryError) as unknown:
        index.enable("ghost")
    assert unknown.value.reason == "extension_unknown"
    with pytest.raises(DiscoveryError) as conflict:
        index.ingest(scan([("again.json", _raw(content_digest="a" * 64))]))
    assert conflict.value.reason == "extension_id_conflict"


def test_capacity_fails_closed():
    index = DiscoveryIndex(max_manifests=1)
    index.ingest(scan([("a.json", _raw())]))
    with pytest.raises(DiscoveryError) as full:
        index.ingest(scan([("b.json", _raw(extension_id="second"))]))
    assert full.value.reason == "capacity_full"
    assert index.size == 1


def test_summary_counts():
    index = _index_with()
    index.enable("word-count")
    index.enable("risky-ext")
    summary = index.summary()
    assert summary == {"total": 3, "enabled": 2, "risky_enabled": 1}


# -- التوافق والعرض --------------------------------------------------------------

def test_host_compatibility_semver():
    manifest = _valid_manifest()
    assert check_host_compatibility(manifest, "9.9.9") is True
    with pytest.raises(DiscoveryError):
        check_host_compatibility(manifest, "not-semver")
    low = scan([("p", _raw(min_host_version="2.0.0"))]).manifests[0]
    assert check_host_compatibility(low, "1.9.9") is False
    assert check_host_compatibility(low, "2.0.0") is True
    assert check_host_compatibility(low, "2.1.0") is True


# -- توسعات حدية (دفعة تكميلية) ------------------------------------------------

def test_issue_cap_at_200():
    entries = [("bad{}.json".format(index), "{oops") for index in range(250)]
    report = scan(entries)
    assert len(report.issues) == 200  # سقف الملاحظات الصارم
    assert not report.manifests


def test_re_enable_after_disable():
    index = _index_with()
    index.enable("word-count")
    index.disable("word-count")
    assert index.enable("word-count") is True  # التفعيل المتكرر مسموح
    assert index.is_enabled("word-count") is True


def test_empty_index_summary():
    index = DiscoveryIndex()
    assert index.summary() == {"total": 0, "enabled": 0, "risky_enabled": 0}
    with pytest.raises(DiscoveryError) as unknown:
        index.get("ghost")
    assert unknown.value.reason == "extension_unknown"


def test_render_digestless_line_without_risky_marker():
    report = scan([("p", _raw())])
    rendered = render_scan(report)
    assert "بلا-بصمة" in rendered
    assert "أذونات-حساسة" not in rendered


def test_render_scan_deterministic_arabic():
    report = scan([
        ("a.json", _raw(content_digest="a" * 64)),
        ("b.json", _raw(extension_id="risky-ext", permissions=["shell"], content_digest="b" * 64)),
        ("bad.json", "{oops"),
    ])
    once = render_scan(report)
    twice = render_scan(report)
    assert once == twice
    assert once.startswith("فحص الإضافات — صالحة: 2 | ملاحظات: 1")
    assert "بصمة-مثبتة" in once and "أذونات-حساسة" in once
    assert "! bad.json [manifest_not_json]" in once
    with pytest.raises(DiscoveryError):
        render_scan("nope")

