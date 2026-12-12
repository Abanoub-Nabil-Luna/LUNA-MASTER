import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import install_requirements as ir  # noqa: E402


def test_parse_requirements_ignores_comments_and_flags():
    text = "# c\nPySide6>=6.6\n\n-r other.txt\npsutil>=5.9  # note\nqrcode[pil]>=7.4\n"
    assert ir.parse_requirements(text) == ['PySide6>=6.6', 'psutil>=5.9', 'qrcode[pil]>=7.4']


def test_package_name_normalisation():
    assert ir.package_name('qrcode[pil]>=7.4') == 'qrcode'
    assert ir.package_name('python_dotenv>=1.0') == 'python-dotenv'
    assert ir.package_name('PySide6>=6.6') == 'pyside6'


def test_core_split_keeps_faster_whisper_optional():
    reqs = ir.parse_requirements((ROOT / 'requirements.txt').read_text(encoding='utf-8'))
    core, other = ir.split_core(reqs)
    names = {ir.package_name(r) for r in core}
    assert {'pyside6', 'psutil', 'numpy'} <= names
    assert 'faster-whisper' in {ir.package_name(r) for r in other}


def test_app_starts_without_faster_whisper_source_guard():
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    wake = (ROOT / 'modules' / 'core' / "core_voice" / 'lok_wake_word.py').read_text(encoding='utf-8')
    assert 'except Exception:\n    WhisperModel = None' in main
    assert 'WhisperModel = None' in wake and 'غير مثبّتة' in wake
