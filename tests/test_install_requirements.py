import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import install_requirements as ir  # noqa: E402


def test_parse_requirements_ignores_comments_and_flags():
    text = "# c\nPySide6>=6.6\n\n-r other.txt\npsutil>=5.9  # note\nqrcode[pil]>=7.4\n"
    assert ir.parse_requirements(text) == [
        "PySide6>=6.6",
        "psutil>=5.9",
        "qrcode[pil]>=7.4",
    ]


def test_package_name_normalisation():
    assert ir.package_name("qrcode[pil]>=7.4") == "qrcode"
    assert ir.package_name("python_dotenv>=1.0") == "python-dotenv"
    assert ir.package_name("PySide6>=6.6") == "pyside6"


def test_declared_core_set_matches_requirement_files():
    names = {ir.package_name(r) for r in ir.load_requirements()}
    assert ir.CORE <= names


def test_core_split_keeps_faster_whisper_optional():
    reqs = ir.parse_requirements((ROOT / "requirements.txt").read_text(encoding="utf-8"))
    core, other = ir.split_core(reqs)
    names = {ir.package_name(r) for r in core}
    assert {"pyside6", "psutil", "numpy"} <= names
    assert "faster-whisper" in {ir.package_name(r) for r in other}


def test_default_install_plan_excludes_all_optional_engines():
    required, selected_optional, all_optional = ir.build_install_plan()
    required_names = {ir.package_name(r) for r in required}
    assert {"pyside6", "psutil", "numpy"} <= required_names
    assert "faster-whisper" in {ir.package_name(r) for r in all_optional}
    assert selected_optional == []


def test_selected_optional_package_installs_only_that_package():
    required, selected_optional, all_optional = ir.build_install_plan(
        optional_packages=["playwright"]
    )
    assert required
    assert [ir.package_name(r) for r in selected_optional] == ["playwright"]
    assert len(all_optional) > len(selected_optional)


def test_all_optional_flag_selects_every_optional_requirement():
    _, selected_optional, all_optional = ir.build_install_plan(with_optional=True)
    assert selected_optional == all_optional
    assert len(selected_optional) > 1


def test_unknown_optional_package_is_rejected():
    try:
        ir.build_install_plan(optional_packages=["not-a-real-feature-package"])
    except ValueError as exc:
        assert "unknown optional package" in str(exc)
    else:
        raise AssertionError("unknown optional package was accepted")


def test_with_optional_and_specific_packages_are_mutually_exclusive():
    try:
        ir.build_install_plan(with_optional=True, optional_packages=["playwright"])
    except ValueError as exc:
        assert "not both" in str(exc)
    else:
        raise AssertionError("conflicting installer options were accepted")


def test_default_main_installs_required_packages_only(monkeypatch, tmp_path):
    (tmp_path / "requirements.txt").write_text(
        "PySide6>=6.6\npsutil>=5.9\nfaster-whisper>=1.0\n",
        encoding="utf-8",
    )
    (tmp_path / "requirements-optional.txt").write_text(
        "playwright>=1.50\npyannote-audio>=3.1\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(ir, "ROOT", tmp_path)
    monkeypatch.setattr(ir, "is_installed", lambda requirement: False)
    installed = []
    monkeypatch.setattr(
        ir,
        "install_one",
        lambda requirement: installed.append(requirement) or True,
    )

    assert ir.main([]) == 0
    assert installed == ["PySide6>=6.6", "psutil>=5.9"]


def test_app_starts_without_faster_whisper_source_guard():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    wake = (
        ROOT
        / "modules"
        / "core"
        / "core_voice"
        / "lok_wake_word.py"
    ).read_text(encoding="utf-8")
    assert "except Exception:\n    WhisperModel = None" in main
    assert "WhisperModel = None" in wake and "غير مثبّتة" in wake


def test_installer_mentions_existing_veio_diagnostic_script():
    installer_batch = (ROOT / "install_all.bat").read_text(encoding="utf-8")
    assert "diagnose_veio.bat" in installer_batch
    assert "diagnose_lok.bat" not in installer_batch
    assert "run_veio.bat" in installer_batch



def test_readme_uses_the_lightweight_installer_flow():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "install_all.bat" in readme
    assert "run_veio.bat" in readme
    assert "--list-optional" in readme
    assert "pip install -r requirements.txt" not in readme



def test_declared_core_set_matches_base_requirements():
    base = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    names = {ir.package_name(r) for r in ir.parse_requirements(base)}
    assert ir.CORE <= names


def test_startup_import_dependencies_are_core():
    assert {
        "pyside6",
        "psutil",
        "sounddevice",
        "python-dotenv",
        "groq",
        "numpy",
    } <= ir.CORE
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "psutil" in main.splitlines()[1]
    assert "import sounddevice as sd" in main
    assert "from dotenv import load_dotenv" in main
    assert "from groq import Groq" in main
    assert "from PySide6.QtWidgets import" in main


def test_legacy_non_core_requirements_are_discoverable_as_optional():
    base = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    base_requirements = ir.parse_requirements(base)
    _, _, all_optional = ir.build_install_plan()
    optional_names = {ir.package_name(r) for r in all_optional}
    non_core_names = {
        ir.package_name(r)
        for r in base_requirements
        if ir.package_name(r) not in ir.CORE
    }
    assert non_core_names <= optional_names


def test_edge_tts_is_declared_as_an_optional_voice_engine():
    optional = (ROOT / "requirements-optional.txt").read_text(encoding="utf-8")
    names = {ir.package_name(r) for r in ir.parse_requirements(optional)}
    assert "edge-tts" in names
    assert "edge-tts" not in ir.CORE


def test_multiple_optional_packages_can_be_selected():
    _, selected_optional, _ = ir.build_install_plan(
        optional_packages=["playwright", "edge-tts"]
    )
    assert {ir.package_name(r) for r in selected_optional} == {
        "playwright",
        "edge-tts",
    }


def test_list_optional_never_installs(monkeypatch, capsys):
    monkeypatch.setattr(
        ir,
        "install_one",
        lambda requirement: (_ for _ in ()).throw(AssertionError("must not install")),
    )
    assert ir.main(["--list-optional"]) == 0
    output = capsys.readouterr().out
    assert "playwright" in output
    assert "edge-tts" in output


def test_requested_optional_failure_returns_nonzero_but_keeps_core_success(
    monkeypatch, tmp_path
):
    (tmp_path / "requirements.txt").write_text(
        "PySide6>=6.6\npsutil>=5.9\n",
        encoding="utf-8",
    )
    (tmp_path / "requirements-optional.txt").write_text(
        "playwright>=1.50\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(ir, "ROOT", tmp_path)
    monkeypatch.setattr(ir, "is_installed", lambda requirement: False)
    monkeypatch.setattr(
        ir,
        "install_one",
        lambda requirement: ir.package_name(requirement) != "playwright",
    )
    assert ir.main(["--optional-package", "playwright"]) == 2



def test_required_failure_takes_precedence_over_optional_failure(
    monkeypatch, tmp_path
):
    (tmp_path / "requirements.txt").write_text(
        "PySide6>=6.6\n",
        encoding="utf-8",
    )
    (tmp_path / "requirements-optional.txt").write_text(
        "playwright>=1.50\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(ir, "ROOT", tmp_path)
    monkeypatch.setattr(ir, "is_installed", lambda requirement: False)
    monkeypatch.setattr(ir, "install_one", lambda requirement: False)
    assert ir.main(["--optional-package", "playwright"]) == 1
