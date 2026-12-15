"""Regression tests for the complete local Windows packaging pipeline."""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_personal_systems_center_is_included_in_the_windows_bundle():
    spec = (ROOT / "VEIO.spec").read_text(encoding="utf-8")
    assert '"personal_systems_center"' in spec
    assert '"personal_systems_ui_helpers"' in spec
    assert 'PROJECT_ROOT / "modules" / "ui"' in spec
    assert 'PROJECT_ROOT / "modules" / "core"' in spec


def test_local_build_compiles_both_avatar_runtimes_before_pyinstaller():
    script = (ROOT / "build_veio.bat").read_text(encoding="utf-8")
    viewer = script.index("call tools\\build_luna_vrm_viewer.bat")
    avatar_pushd = script.index("pushd modules\\avatar3d")
    npm_ci = script.index("call npm ci --no-audit --no-fund")
    avatar_build = script.index("call npm run build")
    pyinstaller = script.index('"%VEIO_PYTHON%" -m PyInstaller --clean --noconfirm VEIO.spec')

    assert viewer < pyinstaller
    assert avatar_pushd < npm_ci < avatar_build < pyinstaller
    assert "modules\\avatar3d\\dist\\index.html" in script
    assert "assets\\luna_avatar\\viewer.bundle.js" in script


def test_local_build_uses_the_shared_dynamic_package_verifier():
    script = (ROOT / "build_veio.bat").read_text(encoding="utf-8")
    workflow = (ROOT / ".github" / "workflows" / "windows-build.yml").read_text(encoding="utf-8")
    verifier_path = ROOT / "packaging" / "windows" / "verify_veio_package.ps1"
    verifier = verifier_path.read_text(encoding="utf-8")

    assert "verify_veio_package.ps1" in script
    assert "verify_veio_package.ps1" in workflow
    for required in (
        "VEIO.exe",
        "data/catalogs/LOKY_ARCHITECTURE_MANIFEST_AR.json",
        "modules/avatar3d/dist/index.html",
        "modules/avatar3d/vendor/motion-engine/src/facs.json",
        "assets/luna_avatar/viewer.bundle.js",
        "Start_VEIO.bat",
        "README_FIRST_AR.txt",
        "check_device_requirements.ps1",
        ".env.example",
        "VERSION",
        "VERSION_INFO_AR.txt",
        "measure_performance.ps1",
        "THIRD_PARTY_LICENSES/duckdb-MIT.txt",
    ):
        assert required in verifier

    # The verifier follows SkillRegistry's direct-child SKILL.md layout rather
    # than keeping a manually maintained list of skill names.
    assert 'Get-ChildItem -LiteralPath $SourceSkillsRoot -Directory' in verifier
    assert 'Test-Path -LiteralPath (Join-Path $_.FullName "SKILL.md")' in verifier
    assert '$SourceSkillFolders.Count' in verifier
    assert 'Get-ChildItem -LiteralPath $folder.FullName -Recurse -File -Force' in verifier
    assert 'Bundled skill file content mismatch:' in verifier
    assert 'Third-party license notice content mismatch:' in verifier
    assert 'Get-FileHash -LiteralPath $sourceFile.FullName -Algorithm SHA256' in verifier
    assert 'skills/safe-project-audit/SKILL.md' not in script


def test_local_build_creates_ci_compatible_zip_verifies_extraction_and_hashes():
    script = (ROOT / "build_veio.bat").read_text(encoding="utf-8")
    assert "root_dir='dist', base_dir='VEIO'" in script
    assert "Expand-Archive -LiteralPath $zip" in script
    assert "verify_veio_package.ps1" in script
    assert "VEIO-Windows-x64.zip.sha256" in script
    assert "Get-FileHash -LiteralPath $zip -Algorithm SHA256" in script


def test_local_build_checks_python_version_and_propagates_failures():
    script = (ROOT / "build_veio.bat").read_text(encoding="utf-8")
    assert "3, 11" in script and "3, 14" in script
    assert "if errorlevel 1 goto failed" in script
    assert "avatar_failed" in script
    assert "exit /b 1" in script
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "build_veio.bat" in readme
    assert "VEIO-Windows-x64.zip.sha256" in readme



def test_local_build_explains_optional_webengine_fallback():
    script = (ROOT / "build_veio.bat").read_text(encoding="utf-8")
    assert "PySide6.QtWebEngineCore" in script
    assert "PySide6.QtWebEngineWidgets" in script
    assert "--optional-package pyside6-webengine" in script
    assert "exit /b 1" in script
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "PySide6-WebEngine" in readme
    assert "Qt الخفيف" in readme


def test_local_build_runs_the_same_isolated_startup_smoke_as_ci():
    script = (ROOT / "build_veio.bat").read_text(encoding="utf-8")
    assert "packaging\\windows\\veio_smoke_test.ps1" in script
    assert "-PackageDirectory \"%CD%\\dist\\VEIO\"" in script
    assert "-TimeoutSeconds 90" in script
    assert script.index("veio_smoke_test.ps1") < script.index("make_archive")



def test_performance_measurement_script_is_bundled_and_documented():
    spec = (ROOT / "VEIO.spec").read_text(encoding="utf-8")
    assert '"packaging" / "windows" / "measure_performance.ps1"' in spec
    package_readme = (ROOT / "packaging" / "windows" / "README_FIRST_AR.txt").read_text(encoding="utf-8")
    assert "measure_performance.ps1" in package_readme
    assert "-DurationSeconds 120" in package_readme



def test_shared_package_verifier_checks_all_license_notices_and_versions():
    verifier = (ROOT / "packaging" / "windows" / "verify_veio_package.ps1").read_text(
        encoding="utf-8"
    )
    spec = (ROOT / "VEIO.spec").read_text(encoding="utf-8")
    build = (ROOT / "build_veio.bat").read_text(encoding="utf-8")
    workflow = (ROOT / ".github" / "workflows" / "windows-build.yml").read_text(
        encoding="utf-8"
    )

    assert 'LICENSES_DIR = PROJECT_ROOT / "THIRD_PARTY_LICENSES"' in spec
    assert "license_datas = [" in spec
    assert 'for path in LICENSES_DIR.glob("*")' in spec
    assert "*license_datas" in spec

    assert 'Get-ChildItem -LiteralPath $SourceLicensesRoot -File -Force' in verifier
    assert "Required third-party license notice is missing:" in verifier
    assert "$SourceVersion" in verifier and "$PackageVersion" in verifier
    assert "verify_veio_package.ps1" in build
    assert "verify_veio_package.ps1" in workflow
    for license_file in (ROOT / "THIRD_PARTY_LICENSES").glob("*"):
        if license_file.is_file():
            assert license_file.name in spec or "license_datas" in spec


def test_windows_ci_uses_the_avatar3d_lockfile_like_the_local_build():
    workflow = (ROOT / ".github" / "workflows" / "windows-build.yml").read_text(
        encoding="utf-8"
    )
    avatar_sections = workflow.split("Push-Location modules/avatar3d")[1:]
    assert len(avatar_sections) == 2
    for section in avatar_sections:
        section = section.split("Pop-Location", 1)[0]
        assert "npm ci --no-audit --no-fund" in section
        assert "npm install --no-audit --no-fund" not in section
