"""Resilient dependency installer for LUNA (run via install_all.bat).

Installs every requirement on its own with ``--no-cache-dir`` so that one
package that fails (no wheel for the user's Python, a locked pip cache, an
antivirus lock ...) does not stop the rest. Core packages are required to start
the app; everything else is optional and only disables its own feature.
"""
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = {'pyside6', 'psutil', 'python-dotenv', 'groq', 'sounddevice', 'edge-tts', 'numpy'}


def parse_requirements(text):
    """Requirement lines without comments, blanks or option flags."""
    out = []
    for raw in text.splitlines():
        line = raw.split('#', 1)[0].strip()
        if line and not line.startswith('-'):
            out.append(line)
    return out


def package_name(requirement):
    name = requirement
    for sep in ('[', '>', '<', '=', '!', '~', ';', ' '):
        name = name.split(sep, 1)[0]
    return name.strip().lower().replace('_', '-')


def split_core(requirements):
    core = [r for r in requirements if package_name(r) in CORE]
    other = [r for r in requirements if package_name(r) not in CORE]
    return core, other


def is_installed(requirement):
    """True when the distribution is already present (we never reinstall those)."""
    try:
        metadata.version(package_name(requirement))
        return True
    except metadata.PackageNotFoundError:
        return False


def install_one(requirement):
    cmd = [sys.executable, '-m', 'pip', 'install', '--no-cache-dir', '--disable-pip-version-check', requirement]
    return subprocess.call(cmd) == 0


def main():
    wanted = []
    for filename in ('requirements.txt', 'requirements-optional.txt'):
        path = ROOT / filename
        if path.is_file():
            for req in parse_requirements(path.read_text(encoding='utf-8')):
                if req not in wanted:
                    wanted.append(req)
    core, other = split_core(wanted)
    failed_core, failed_optional = [], []
    for req in core + other:
        if is_installed(req):
            print('already installed, skipping:', req, flush=True)
            continue
        print('\n>>> installing', req, flush=True)
        if not install_one(req):
            (failed_core if req in core else failed_optional).append(req)
    print('\n==================== summary ====================')
    print('Python', sys.version.split()[0])
    print('installed:', len(wanted) - len(failed_core) - len(failed_optional), 'of', len(wanted))
    if failed_optional:
        print('optional packages that failed (their feature stays off):')
        for req in failed_optional:
            print('   -', req)
    if failed_core:
        print('CORE packages that failed (LUNA cannot start without them):')
        for req in failed_core:
            print('   -', req)
        print('Tip: Python 3.12 or 3.13 has the widest wheel support; try it if a core package fails.')
        return 1
    print('core packages OK - run run_luna.bat')
    return 0


if __name__ == '__main__':
    sys.exit(main())
