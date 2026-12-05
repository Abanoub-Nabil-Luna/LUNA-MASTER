"""Render a pytest JUnit report as a GitHub Actions job summary.

A failing CI run used to say only "Process completed with exit code 1"; the
names of the failing tests were buried in the log, which needs repository
access to download. This writes them onto the run page instead, so anyone
looking at the run can see what broke.

Usage: python scripts/ci_test_summary.py pytest-report.xml
"""

from __future__ import annotations

import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_LISTED = 40
MAX_MESSAGE = 160


def _summary_target() -> Path | None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    return Path(path) if path else None


def _emit(lines: list[str]) -> None:
    text = "\n".join(lines) + "\n"
    target = _summary_target()
    if target is not None:
        with target.open("a", encoding="utf-8") as handle:
            handle.write(text)
    # Also to stdout, so running this locally is useful.
    print(text)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2

    report = Path(argv[1])
    if not report.is_file():
        _emit(["## Tests", "", f"No report at `{report}` — the run died early."])
        return 0

    try:
        root = ET.parse(report).getroot()
    except ET.ParseError as exc:
        _emit(["## Tests", "", f"Report could not be parsed: {exc}"])
        return 0

    suites = root.iter("testsuite") if root.tag == "testsuites" else [root]
    totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    problems: list[tuple[str, str, str]] = []

    for suite in suites:
        for key in totals:
            totals[key] += int(suite.get(key, 0) or 0)
        for case in suite.iter("testcase"):
            for kind in ("failure", "error"):
                node = case.find(kind)
                if node is None:
                    continue
                name = f"{case.get('classname', '')}::{case.get('name', '')}"
                message = (node.get("message") or "").strip().replace("\n", " ")
                problems.append((kind, name.lstrip(":"), message[:MAX_MESSAGE]))

    passed = totals["tests"] - totals["failures"] - totals["errors"] - totals["skipped"]
    lines = [
        "## Tests",
        "",
        f"{passed} passed, {totals['failures']} failed, "
        f"{totals['errors']} errored, {totals['skipped']} skipped",
    ]

    if problems:
        lines += ["", f"### Failing ({len(problems)})", ""]
        for kind, name, message in problems[:MAX_LISTED]:
            lines.append(
                f"- **{name}** — {kind}: {message}"
                if message
                else f"- **{name}** — {kind}"
            )
        if len(problems) > MAX_LISTED:
            lines.append(f"- … and {len(problems) - MAX_LISTED} more")

    _emit(lines)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
