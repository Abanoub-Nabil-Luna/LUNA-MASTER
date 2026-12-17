"""اختبارات حزم التقارير: بنية صارمة، بصمات ذاتية، وعرض حتمي."""

import pytest

from modules.core.luna_report_packager import (
    PackageSection,
    PackagerError,
    ReportPackager,
    render_package,
    sha256_hex,
    verify_package,
)


def _section(section_id="summary", title="الملخص", body="نص الملخص"):
    return PackageSection(section_id=section_id, title=title, body=body)


# -- البناء -------------------------------------------------------------------

def test_add_and_build_with_stable_order():
    packager = ReportPackager()
    packager.add(_section(section_id="alpha", title="أولًا"))
    packager.add(_section(section_id="beta", title="ثانيًا"))
    package = packager.build()
    assert [section.section_id for section in package.sections] == ["alpha", "beta"]
    assert len(package.manifest.section_digests) == 2
    assert len(package.package_digest) == 64


def test_duplicate_id_and_capacity_rejected():
    packager = ReportPackager()
    packager.add(_section(section_id="dup"))
    with pytest.raises(PackagerError) as err:
        packager.add(_section(section_id="dup", title="عنوان آخر"))
    assert err.value.code == "section_duplicate"
    many = ReportPackager()
    with pytest.raises(PackagerError) as full:
        for index in range(101):
            many.add(_section(section_id="s_{}".format(index)))
    assert full.value.code == "capacity_full"


def test_empty_package_rejected():
    with pytest.raises(PackagerError) as err:
        ReportPackager().build()
    assert err.value.code == "empty_package"


def test_section_validation_codes():
    cases = [
        (_section(section_id="Bad Id"), "section_id_invalid"),
        (_section(title="  "), "title_invalid"),
        (_section(body=None), "body_invalid"),
    ]
    for section, expected in cases:
        with pytest.raises(PackagerError) as err:
            section.__post_init__() if False else PackageSection(
                section_id=section.section_id, title=section.title, body=section.body,
            )
        assert err.value.code == expected


# -- البصمات والتحقق ----------------------------------------------------------

def test_digest_changes_when_body_changes():
    first = _section(body="نسخة أولى").digest
    second = _section(body="نسخة ثانية").digest
    assert first != second
    assert sha256_hex("نص") == sha256_hex("نص")  # حتمية البصمة نفسها


def test_verify_healthy_package_has_no_issues():
    packager = ReportPackager()
    packager.add(_section(section_id="summary"))
    package = packager.build()
    assert verify_package(package) == ()


def test_verify_detects_tampered_manifest():
    packager = ReportPackager()
    packager.add(_section(section_id="summary"))
    package = packager.build()
    tampered = package.manifest.package_digest[:-1] + ("0" if package.manifest.package_digest[-1] != "0" else "1")
    from modules.core.luna_report_packager import PackageManifest, ReportPackage as RP
    broken = RP(sections=package.sections, manifest=PackageManifest(
        section_ids=package.manifest.section_ids,
        section_digests=package.manifest.section_digests,
        package_digest=tampered,
    ))
    issues = verify_package(broken)
    assert issues == ("package_digest_mismatch",)


def test_verify_rejects_wrong_type():
    with pytest.raises(PackagerError) as err:
        verify_package("nope")  # type: ignore[arg-type]
    assert err.value.code == "package_invalid"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_package_deterministic_arabic():
    packager = ReportPackager()
    packager.add(_section(section_id="summary", title="الملخص", body="سطر واحد"))
    package = packager.build()
    once = render_package(package)
    assert once == render_package(package)
    assert once.startswith("حزمة التقرير — أقسام: 1 | بصمة الحزمة: ")
    assert "## الملخص (summary)" in once
    assert "سطر واحد" in once
    assert "[بصمة: " in once
    with pytest.raises(PackagerError):
        render_package("nope")  # type: ignore[arg-type]
