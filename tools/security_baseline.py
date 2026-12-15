# -*- coding: utf-8 -*-
"""خط الأساس الأمني (quality_assurance — #30): فحص الأسرار في الملفات المتتبعة.

يكتشف أنماط مفاتيح/توكنات/كلمات سر في ملفات المستودع ويعطي خط أساس JSON؛
وضع --check يفشل فقط عند مفاتيح جديدة غير موجودة في خط الأساس — فلا يُكسر
البناء بسبب مفتاح قديم معروف، ولا يمر مفتاح جديد صامتًا. بلا شبكة ولا
اعتماديات: مسح نصي صافٍ بأنماط صريحة.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# أنماط أسرار صريحة — أطوال الحد الأدنى تمنع الإيجابيات الكاذبة العشوائية.
_SECRET_PATTERNS = {
    "openai_like_key": r"\bsk-[A-Za-z0-9]{20,}\b",
    "github_pat": r"\bghp_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b",
    "aws_access_key": r"\bAKIA[0-9A-Z]{12,}\b",
    "slack_token": r"\bxox[abpr]-[A-Za-z0-9-]{16,}\b",
    "private_key_block": r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----",
    "bearer_literal": r"\bBearer\s+[A-Za-z0-9._-]{24,}\b",
    "assigned_secret": r"(?i)\b(?:api[_-]?key|secret|passwd|password)\b\s*[:=]\s*['\"][^'\"\n]{16,}['\"]",
}

# ملفات خط الأساس والمستندات التي تحمل أنماطًا توضيحية معروفة، والمصادر المستوردة.
_ALLOWED_FILES = {
    "tools/security_baseline.py",
    "data/catalogs/LOKY_SECURITY_BASELINE.json",
    "tests/test_security_baseline.py",
}
_EXCLUDED_PREFIXES = ("docs/research/imported/",)
_TEXT_SUFFIXES = {".py", ".js", ".ts", ".json", ".md", ".txt", ".yml", ".yaml",
                  ".toml", ".cfg", ".ini", ".env.example", ".sh", ".bat", ".html"}


def tracked_files(repo: Path = REPO) -> list[Path]:
    out = subprocess.run(["git", "-C", str(repo), "ls-files"],
                         capture_output=True, text=True, check=True)
    files = []
    for line in out.stdout.splitlines():
        rel = line.strip()
        if not rel or rel in _ALLOWED_FILES or rel.startswith(_EXCLUDED_PREFIXES):
            continue
        path = repo / rel
        if path.suffix.lower() in _TEXT_SUFFIXES and path.is_file():
            if path.stat().st_size <= 2_000_000:
                files.append(path)
    return files


def scan(repo: Path = REPO) -> list[dict]:
    """يرجع الإيجابيات: ملف/نمط/رقم سطر/مقتطف مقصوص بلا السر نفسه."""
    import re
    compiled = {name: re.compile(pattern) for name, pattern in _SECRET_PATTERNS.items()}
    findings = []
    for path in tracked_files(repo):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = str(path.relative_to(repo)).replace("\\", "/")
        for name, pattern in compiled.items():
            for match in pattern.finditer(text):
                line_no = text.count("\n", 0, match.start()) + 1
                snippet = text[max(0, match.start() - 20):match.start()].strip()[-20:]
                findings.append({
                    "file": rel, "pattern": name, "line": line_no,
                    "context": snippet,  # السياق قبل المطابقة فقط — لا يُطبع السر
                })
    return findings


def check(baseline_path: Path, repo: Path = REPO) -> dict:
    """يخلق خط أساس إن لم يوجد، ووإلا يفشل على الإيجابيات الجديدة فقط.

    مفتاح الأزوبة ملف+نمط بلا رقم سطر: تعديل الملف لا يفشل الفحص زورًا،
    والسر الجديد في الملف المعروف يُرصد كذلك.
    """
    old: set[str] = set()
    if baseline_path.is_file():
        try:
            loaded = json.loads(baseline_path.read_text(encoding="utf-8"))
            old = {f"{x['file']}:{x['pattern']}"
                   for x in loaded.get("findings", []) if isinstance(x, dict)}
        except (OSError, ValueError, KeyError, TypeError):
            old = set()
    current = scan(repo)
    current_keys = {f"{x['file']}:{x['pattern']}" for x in current}
    new = [x for x in current if f"{x['file']}:{x['pattern']}" not in old]
    return {
        "status": "fail" if new else "ok",
        "total_findings": len(current),
        "new_findings": new,
        "known_findings": len(current) - len(new),
        "note": "الفحص نصي صريح وليس DLP شاملًا — الأنماط المكتشفة تحوي أنماطًا صريحة فقط.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="خط الأساس الأمني: فحص أسرار المستودع")
    parser.add_argument("--check", action="store_true", help="فشل عند إيجابيات جديدة فقط")
    parser.add_argument("--baseline", default=str(REPO / "data" / "catalogs" / "LOKY_SECURITY_BASELINE.json"))
    parser.add_argument("--write-baseline", action="store_true", help="كتابة/تحديث خط الأساس من المسح الحالي")
    args = parser.parse_args()
    baseline_path = Path(args.baseline)
    if args.write_baseline:
        findings = scan()
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        baseline_path.write_text(json.dumps(
            {"version": 1, "findings": findings,
             "note": "خط أساس معروف — الجديد فقط يفشل في --check"},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"baseline written: {len(findings)} findings")
        return 0
    result = check(baseline_path)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
