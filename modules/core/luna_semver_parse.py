"""luna_semver_parse — تحليل إصدارات.

إصدارات دلالية ومقارنتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import re as _re

SEMVER_PATTERN = _re.compile(
    r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.\-]+))?(?:\+([0-9A-Za-z.\-]+))?$"
)


def parse_version(version):
        "يحلل إصدارًا دلاليًا."
        version = str(version).strip()
        match = SEMVER_PATTERN.match(version)
        if not match:
                raise ValueError("invalid semver: " + version)
        major, minor, patch = (int(match.group(i)) for i in (1, 2, 3))
        return {
                "major": major,
                "minor": minor,
                "patch": patch,
                "prerelease": match.group(4) or "",
                "build": match.group(5) or "",
        }


def compare_versions(left, right):
        "يقارن إصدارين: -1 أو 0 أو 1."
        a = parse_version(left)
        b = parse_version(right)
        left_key = (a["major"], a["minor"], a["patch"])
        right_key = (b["major"], b["minor"], b["patch"])
        if left_key != right_key:
                return -1 if left_key < right_key else 1
        if a["prerelease"] != b["prerelease"]:
                if not a["prerelease"]:
                        return 1
                if not b["prerelease"]:
                        return -1
                return -1 if a["prerelease"] < b["prerelease"] else 1
        return 0


def bump_version(version, part="patch"):
        "يرفع جزءًا من الإصدار."
        parsed = parse_version(version)
        part = str(part)
        if part == "major":
                parsed["major"] += 1
                parsed["minor"] = 0
                parsed["patch"] = 0
        elif part == "minor":
                parsed["minor"] += 1
                parsed["patch"] = 0
        elif part == "patch":
                parsed["patch"] += 1
        else:
                raise ValueError("part must be major/minor/patch")
        parsed["prerelease"] = ""
        parsed["build"] = ""
        return format_version(parsed)


def format_version(parsed):
        "ينسّق قاموس إصدار إلى نص."
        version = "{major}.{minor}.{patch}".format(**parsed)
        if parsed["prerelease"]:
                version += "-" + parsed["prerelease"]
        if parsed["build"]:
                version += "+" + parsed["build"]
        return version


def is_stable(version):
        "هل الإصدار ثابت (بلا ما قبل إطلاق)؟"
        return parse_version(version)["prerelease"] == ""


__all__ = [
        "parse_version", "compare_versions", "bump_version",
        "format_version", "is_stable", "SEMVER_PATTERN",
]
