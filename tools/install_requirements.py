"""Install VEIO startup dependencies without pulling every optional engine.

The default install is intentionally small. Feature-specific dependencies can be
selected explicitly, or all optional requirements can be installed on request.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
CORE = {
    "pyside6",
    "psutil",
    "python-dotenv",
    "groq",
    "sounddevice",
    "numpy",
}


def parse_requirements(text: str) -> list[str]:
    """Return requirement lines without comments, blanks or pip option flags."""
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if line and not line.startswith("-"):
            out.append(line)
    return out


def package_name(requirement: str) -> str:
    """Normalise a requirement specifier to its distribution name."""
    name = requirement
    for sep in ("[", ">", "<", "=", "!", "~", ";", " "):
        name = name.split(sep, 1)[0]
    return name.strip().lower().replace("_", "-")


def split_core(requirements: Sequence[str]) -> tuple[list[str], list[str]]:
    core = [r for r in requirements if package_name(r) in CORE]
    other = [r for r in requirements if package_name(r) not in CORE]
    return core, other


def load_requirements(root: Path = ROOT) -> list[str]:
    """Read both requirement files, preserving order and removing duplicates."""
    wanted: list[str] = []
    for filename in ("requirements.txt", "requirements-optional.txt"):
        path = root / filename
        if not path.is_file():
            continue
        for requirement in parse_requirements(path.read_text(encoding="utf-8")):
            if requirement not in wanted:
                wanted.append(requirement)
    return wanted


def build_install_plan(
    root: Path | None = None,
    *,
    with_optional: bool = False,
    optional_packages: Sequence[str] | None = None,
) -> tuple[list[str], list[str], list[str]]:
    """Return (required, selected_optional, all_optional) requirements.

    Optional packages are excluded by default. Callers may opt into all of
    them or request specific distribution names, e.g. playwright.
    """
    if with_optional and optional_packages:
        raise ValueError("use either with_optional or optional_packages, not both")

    requirements_root = ROOT if root is None else root
    required, all_optional = split_core(load_requirements(requirements_root))
    requested = {package_name(name) for name in (optional_packages or [])}
    available = {package_name(req) for req in all_optional}
    unknown = sorted(requested - available)
    if unknown:
        raise ValueError(
            "unknown optional package(s): "
            + ", ".join(unknown)
            + ". Run with --list-optional to see available packages."
        )

    if with_optional:
        selected_optional = list(all_optional)
    elif requested:
        selected_optional = [
            req for req in all_optional if package_name(req) in requested
        ]
    else:
        selected_optional = []
    return required, selected_optional, all_optional


def is_installed(requirement: str) -> bool:
    """True when the distribution is already present (never reinstall it)."""
    try:
        metadata.version(package_name(requirement))
        return True
    except metadata.PackageNotFoundError:
        return False


def install_one(requirement: str) -> bool:
    cmd = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--no-cache-dir",
        "--disable-pip-version-check",
        requirement,
    ]
    return subprocess.call(cmd) == 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install VEIO startup dependencies and optional feature engines."
    )
    parser.add_argument(
        "--with-optional",
        action="store_true",
        help="install every optional requirement (may be large and resource intensive)",
    )
    parser.add_argument(
        "--optional-package",
        action="append",
        default=[],
        metavar="NAME",
        help="install one optional package by distribution name; may be repeated",
    )
    parser.add_argument(
        "--list-optional",
        action="store_true",
        help="list optional packages without installing them",
    )
    args = parser.parse_args(argv)

    try:
        required, selected_optional, all_optional = build_install_plan(
            with_optional=args.with_optional,
            optional_packages=args.optional_package,
        )
    except ValueError as exc:
        parser.error(str(exc))

    if args.list_optional:
        print("Optional packages (not installed by default):")
        for requirement in all_optional:
            print("  ", requirement)
        print(
            "\nInstall a selection with --optional-package NAME, "
            "or everything with --with-optional."
        )
        return 0

    if not required:
        print("No startup requirements were found in requirements.txt.")
        return 1

    failed_required: list[str] = []
    failed_optional: list[str] = []
    succeeded = 0
    selected = required + selected_optional

    for requirement in required:
        if is_installed(requirement):
            print("already installed, skipping:", requirement, flush=True)
            succeeded += 1
            continue
        print("\n>>> installing", requirement, flush=True)
        if install_one(requirement):
            succeeded += 1
        else:
            failed_required.append(requirement)

    for requirement in selected_optional:
        if is_installed(requirement):
            print("already installed, skipping:", requirement, flush=True)
            succeeded += 1
            continue
        print("\n>>> installing optional", requirement, flush=True)
        if install_one(requirement):
            succeeded += 1
        else:
            failed_optional.append(requirement)

    print("\n==================== summary ====================")
    print("Python", sys.version.split()[0])
    print("installed or already present:", succeeded, "of", len(selected))

    if not args.with_optional and not args.optional_package:
        print(
            "Skipped",
            len(all_optional),
            "optional packages. Use --list-optional to inspect them.",
        )

    if failed_optional:
        print("Optional packages that failed (their features stay off):")
        for requirement in failed_optional:
            print("   -", requirement)
        # An explicitly requested add-on must not be reported as successful.
        # This does not prevent VEIO from running with its required set.
        if args.with_optional or args.optional_package:
            return 2

    if failed_required:
        print("Required startup packages that failed (VEIO may not start):")
        for requirement in failed_required:
            print("   -", requirement)
        print("Tip: Python 3.12 or 3.13 has the widest wheel support.")
        return 1

    print("Startup dependencies OK - run run_veio.bat")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
