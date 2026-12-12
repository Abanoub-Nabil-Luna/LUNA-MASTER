from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def test_product_brand_and_assistant_persona_are_separate():
    main = (BASE / "main.py").read_text(encoding="utf-8")
    brand = (BASE / "modules" / "core" / "ui_support" / "lok_brand.py").read_text(encoding="utf-8")

    assert "app.setApplicationName('VEIO')" in main
    assert "window.setWindowTitle('VEIO — مساعدك الذكي')" in main
    assert "rail_brand = QLabel('VEIO')" in main
    assert 'أنا LUNA' in main
    assert "WakeWordWorker('لونا')" in main
    assert 'APP_BRAND_EN = "VEIO"' in brand
    assert 'PERSONA_EN = "LUNA"' in brand
    assert 'BRAND_EN = PERSONA_EN' in brand


def test_release_bundle_uses_veio_names_only():
    spec = (BASE / "VEIO.spec").read_text(encoding="utf-8")
    workflow = (BASE / ".github" / "workflows" / "windows-build.yml").read_text(encoding="utf-8")
    assert 'name="VEIO"' in spec
    assert 'VEIO_icon.ico' in spec
    assert 'packaging" / "windows" / "Start_VEIO.bat' in spec
    assert "VEIO.spec" in workflow
    assert "dist/VEIO/VEIO.exe" in workflow
    assert "VEIO-Windows-x64.zip" in workflow


def test_startup_and_build_scripts_keep_luna_as_the_persona():
    starter = (BASE / "packaging" / "windows" / "Start_VEIO.bat").read_text(encoding="utf-8")
    guide = (BASE / "packaging" / "windows" / "README_FIRST_AR.txt").read_text(encoding="utf-8")
    assert "VEIO.exe" in starter
    assert "شخصية المساعد LUNA" in guide
