# -*- coding: utf-8 -*-
"""خط الأساس الأمني التشغيلي — نظام #30 (quality_assurance).

يكمل هذا الفاحص البند التشغيلي في سجل التدقيق للنظام 30 بجانب أداة
المستودع «tools/security_baseline.py» (التي تمسح الملفات المتتبعة في
المستودع): هنا الفحص التشغيلي لبيئة التشغيل الحية، بلا شبكة وبلا
اعتماديات خارجية، عبر ثلاثة فحوصات:

1) مفاتيح/توكنات مكشوفة في ملفات الإعدادات القابلة للكتابة (.env،
   memory.json، integrations.json، user_profile.json، extensions_state.json،
   *.key/*.pem) — بالأنماط الصريحة فقط، وسياق مُشوَّه لا يعرض قيمة السر.
2) صلاحيات ملفات الذاكرة/الحالة (قابلية الكتابة من المجموعة أو الآخرين)
   عبر os.stat مع دالة stat قابلة للحقن للاختبارات.
3) وجود بوابات الأمان المعلنة: «luna_gate» و«modules.foundation.path_safety»
   عبر importlib.util.find_spec دون أي استيراد فعلي أو أثر جانبي.

مبدأ ثابت: لا قراءة تعرض قيم أسرار حقيقية ولا إرسال أي شيء للشبكة؛
النتيجة تقرير JSON قابل للعرض عبر render_report.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import stat as stat_module
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

__all__ = [
    "SECRET_PATTERNS",
    "check_memory_file_permissions",
    "check_security_gates",
    "check_writable_config_secrets",
    "main",
    "render_report",
    "run_security_baseline",
]

MAX_FINDINGS = 50
MAX_SCAN_CHARS = 2_000_000
MAX_CONFIG_FILES = 50

#: أنماط أسرار صريحة فقط: لا تمسح قيمًا اعتيادية، ولا تعرض السر في السياق.
SECRET_PATTERNS: tuple[tuple[str, "re.Pattern[str]"], ...] = (
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("github_pat", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack_token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("bearer_header", re.compile(r"\bbearer\s+[A-Za-z0-9._~+/=-]{16,}", re.IGNORECASE)),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "assigned_secret",
        re.compile(
            r"(?i)\b(api[_-]?key|secret|passwd|password|token)\b[\"']?\s*[:=]\s*[\"']?[^\s\"']{12,}"
        ),
    ),
)

#: أسماء ملفات الإعدادات/الحالة المعروفة في هذا المستودع.
CONFIG_BASENAMES = (
    ".env",
    "memory.json",
    "integrations.json",
    "user_profile.json",
    "extensions_state.json",
)
CONFIG_DIR_CANDIDATES = ("", "data")
CONFIG_SUFFIX_GLOBS = ("*.env", "*.key", "*.pem")

#: ملفات الذاكرة/الحالة التي يفحص فاحص الصلاحيات.
MEMORY_FILES = (
    "memory.json",
    "extensions_state.json",
    "integrations.json",
    "user_profile.json",
)

#: بوابات الأمان المعلنة ومرشحات أسماء وحداتها (بدون استيراد فعلي).
GATE_CANDIDATES = {
    "luna_gate": ("luna_gate", "modules.core.luna_gate"),
    "path_safety": ("modules.foundation.path_safety", "path_safety"),
}


def _redact_context(text: str, start: int, end: int, span: int = 28) -> str:
    """سياق مُشوَّه حول المطابقة: قيمة السر نفسها تُستبدل بكتل حجب."""
    before = text[max(0, start - span) : start]
    after = text[end : end + span]
    context = (before + "████████" + after).replace("\n", " ").replace("\r", " ")
    return context.strip()


def _candidate_config_files(project_root: Path) -> list[Path]:
    """ملفات الإعدادات الموجودة فعليًا حول الجذر (مرتبة، بلا تكرار)."""
    root = Path(project_root)
    candidates: list[Path] = []
    for sub in CONFIG_DIR_CANDIDATES:
        base = root / sub if sub else root
        for name in CONFIG_BASENAMES:
            candidates.append(base / name)
    for pattern in CONFIG_SUFFIX_GLOBS:
        try:
            candidates.extend(sorted(root.glob(pattern))[:20])
        except OSError:
            continue
    seen: set[str] = set()
    found: list[Path] = []
    for path in candidates:
        try:
            key = str(path.resolve())
            if key in seen or not path.is_file():
                continue
            seen.add(key)
        except OSError:
            continue
        found.append(path)
        if len(found) >= MAX_CONFIG_FILES:
            break
    return found


def check_writable_config_secrets(project_root: Path) -> dict[str, Any]:
    """فحص 1: أنماط أسرار في ملفات إعدادات قابلة للكتابة (سياق مُشوَّه).

    الملفات للقراءة فقط (حسب os.access) تُتخطى: تعديلها خارج نطاق الفحص
    التشغيلي، ومسح المستودع المتتبع من مهمة tools/security_baseline.py.
    """
    root = Path(project_root)
    findings: list[dict[str, Any]] = []
    scanned = 0
    skipped_readonly = 0
    for path in _candidate_config_files(root):
        try:
            if not os.access(path, os.W_OK):
                skipped_readonly += 1
                continue
            text = path.read_text(encoding="utf-8", errors="replace")[:MAX_SCAN_CHARS]
        except OSError:
            continue
        scanned += 1
        for rule_id, pattern in SECRET_PATTERNS:
            match = pattern.search(text)
            if match is None:
                continue
            findings.append(
                {
                    "file": str(path),
                    "rule_id": rule_id,
                    "context": _redact_context(text, match.start(), match.end()),
                    "severity": "high",
                }
            )
            if len(findings) >= MAX_FINDINGS:
                break
        if len(findings) >= MAX_FINDINGS:
            break
    return {
        "check": "writable_config_secrets",
        "scanned_files": scanned,
        "skipped_readonly": skipped_readonly,
        "findings": findings,
        "status": "fail" if findings else "pass",
    }


def check_memory_file_permissions(
    project_root: Path, stat_fn: Callable[[Any], Any] | None = None
) -> dict[str, Any]:
    """فحص 2: صلاحيات ملفات الذاكرة/الحالة (0o022 = كتابة من مجموعة/آخرين).

    stat_fn قابل للحقن للاختبارات ومنصات لا تطبق POSIX كاملًا؛ الفحص
    استرشادي (warn لا fail) لأنه لا يعرف سياسة التشغيل الفعلية.
    """
    root = Path(project_root)
    reader = stat_fn if stat_fn is not None else os.stat
    entries: list[dict[str, Any]] = []
    for name in MEMORY_FILES:
        path = root / name
        try:
            if not path.is_file():
                continue
        except OSError:
            continue
        try:
            mode = stat_module.S_IMODE(reader(path).st_mode)
        except OSError as exc:
            entries.append(
                {
                    "file": name,
                    "mode": None,
                    "group_or_world_writable": None,
                    "error": type(exc).__name__,
                }
            )
            continue
        entries.append(
            {
                "file": name,
                "mode": oct(mode),
                "group_or_world_writable": bool(mode & 0o022),
            }
        )
    flagged = [entry["file"] for entry in entries if entry.get("group_or_world_writable")]
    return {
        "check": "memory_file_permissions",
        "entries": entries,
        "flagged": flagged,
        "status": "warn" if flagged else "pass",
        "note": "الفحص استرشادي على Windows حيث صلاحيات POSIX غير مطبقة بالكامل.",
    }


def check_security_gates() -> dict[str, Any]:
    """فحص 3: وجود بوابات الأمان المعلنة دون استيراد فعلي (find_spec فقط)."""
    gates: dict[str, Any] = {}
    for gate, candidates in GATE_CANDIDATES.items():
        found: str | None = None
        for module_name in candidates:
            try:
                spec = importlib.util.find_spec(module_name)
            except (ImportError, ValueError):
                spec = None
            if spec is not None:
                found = module_name
                break
        gates[gate] = {"available": found is not None, "module": found or candidates[0]}
    missing = sorted(name for name, info in gates.items() if not info["available"])
    return {
        "check": "security_gates",
        "gates": gates,
        "missing": missing,
        "status": "warn" if missing else "pass",
    }


def run_security_baseline(
    project_root: str | Path, *, stat_fn: Callable[[Any], Any] | None = None
) -> dict[str, Any]:
    """يجري الفحوصات الثلاثة ويعيد تقريرًا قابلًا للعرض بلا أي أثر كتابي."""
    root = Path(project_root).expanduser()
    checks = [
        check_writable_config_secrets(root),
        check_memory_file_permissions(root, stat_fn=stat_fn),
        check_security_gates(),
    ]
    statuses = {check["status"] for check in checks}
    if "fail" in statuses:
        status = "fail"
    elif "warn" in statuses:
        status = "warn"
    else:
        status = "pass"
    return {
        "tool": "security_baseline_runtime",
        "system": "quality_assurance (#30)",
        "project_root": str(root),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "checks": checks,
        "privacy": "لا قراءة لقيم الأسرار ولا إرسال للشبكة؛ السياقات مُشوَّهة.",
        "repo_scan_tool": "tools/security_baseline.py يمسح الملفات المتتبعة في المستودع.",
    }


def render_report(report: dict[str, Any]) -> str:
    """تقرير عربي قابل للعرض من قاموس run_security_baseline."""
    lines = [
        "خط الأساس الأمني التشغيلي — النظام 30 (quality_assurance)",
        "الحالة العامة: " + str(report.get("status", "?")).upper(),
        "الجذر: " + str(report.get("project_root", "?")),
        "أُنشئ: " + str(report.get("generated_at", "?")),
        "",
    ]
    for check in report.get("checks", []):
        lines.append("— " + str(check.get("check", "?")) + " : " + str(check.get("status", "?")))
        for finding in check.get("findings", []) or []:
            lines.append("  · إيجابي [" + str(finding.get("rule_id")) + "] في " + str(finding.get("file")))
            lines.append("    سياق مُشوَّه: " + str(finding.get("context", "")))
        for entry in check.get("entries", []) or []:
            lines.append(
                "  · " + str(entry.get("file")) + " : النمط " + str(entry.get("mode"))
                + " | كتابة من مجموعة/آخرين: "
                + ("نعم" if entry.get("group_or_world_writable") else "لا")
            )
        for name, info in (check.get("gates", {}) or {}).items():
            state = "متاحة" if info.get("available") else "غير متاحة"
            lines.append("  · بوابة " + str(name) + " : " + state + " (" + str(info.get("module", "")) + ")")
    lines.append("")
    lines.append(str(report.get("privacy", "")))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """واجهة سطر أوامر: --root <جذر> [--json]؛ يفشل فقط عند حالة fail."""
    parser = argparse.ArgumentParser(description="خط الأساس الأمني التشغيلي (النظام 30)")
    parser.add_argument("--root", default=".", help="جذر بيئة التشغيل المراد فحصها")
    parser.add_argument("--json", action="store_true", help="طباعة JSON بدل التقرير النصي")
    args = parser.parse_args(argv)
    report = run_security_baseline(args.root)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(render_report(report))
    return 0 if report["status"] != "fail" else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
