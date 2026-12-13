# -*- coding: utf-8 -*-
"""VEIO command-risk classifier.

Inspired by LobsterAI's MIT-licensed commandDanger design. Classification only:
this module never executes a command or grants permission. Every shell action
must still pass VEIO's central live approval gate.
"""
from __future__ import annotations

import base64
import re
import shlex
from dataclasses import asdict, dataclass

MAX_COMMAND_CHARS = 8_000
MAX_SEGMENTS = 80
MAX_FINDINGS = 20
_QUOTES = {"'", '"', chr(96)}

@dataclass(frozen=True)
class RiskFinding:
    level: str
    rule: str
    reason: str
    line: int
    excerpt: str

_CRITICAL = {"format", "diskpart", "bcdedit", "mbr2gpt", "clear-disk",
             "remove-partition", "initialize-disk"}
_DESTRUCTIVE = {"rm", "del", "erase", "rmdir", "rd", "remove-item",
                "remove-itemproperty", "clear-content", "shred"}
_CAUTION = {"powershell", "powershell.exe", "pwsh", "pwsh.exe", "cmd", "cmd.exe",
            "reg", "reg.exe", "taskkill", "stop-process", "shutdown",
            "restart-computer", "winget", "choco", "scoop", "pip", "pip3",
            "npm", "npx", "sc", "net", "robocopy", "move", "move-item",
            "copy", "copy-item"}

_CRITICAL_PATTERNS = (
    re.compile(r"^cipher\s+/w(?:\s|$)", re.I),
    re.compile(r"^reg(?:\.exe)?\s+delete\s+(?:hklm|hkcr|hkey_local_machine|hkey_classes_root)(?:\\|\s|$)", re.I),
    re.compile(r"^dism\b.*\bremove-(?:package|capability|feature)\b", re.I),
    re.compile(r"^sfc\s+/scannow\s*(?:&&|&)", re.I),
    re.compile(r"^\bformat\s+[a-z]:", re.I),
    re.compile(r"^\b(?:diskpart|bcdedit|mbr2gpt|clear-disk|remove-partition|initialize-disk)\b", re.I),
    re.compile(r"^\b(?:rd|rmdir|del|erase)\b.*\s/[sfpq]+\s+[a-z]:\\?$", re.I),
)
_DESTRUCTIVE_PATTERNS = (
    re.compile(r"^git\s+reset\s+.*--hard\b", re.I),
    re.compile(r"^git\s+clean\s+.*(?:-f|--force)", re.I),
    re.compile(r"^git\s+push\b.*(?:--force|-f)(?:\s|$)", re.I),
    re.compile(r"^reg(?:\.exe)?\s+delete\b", re.I),
    re.compile(r"^\b(?:rm|del|erase|rmdir|rd|remove-item|remove-itemproperty|clear-content|shred)\b", re.I),
    re.compile(r"\b(?:shutil\.rmtree|os\.(?:remove|unlink)|unlinkSync|rmSync|fs\.rm\s*\()", re.I),
    re.compile(r"\b(?:drop\s+(?:table|database)|truncate\s+table)\b", re.I),
    re.compile(r"\b(?:set-content|out-file|clear-content)\b", re.I),
)
_CAUTION_PATTERNS = (
    re.compile(r"(?:^|\s)(?:sudo\s+)?(?:apt|apt-get|dnf|yum|brew)\s+install\b", re.I),
    re.compile(r"\b(?:invoke-expression|iex)\b", re.I),
    re.compile(r"\b(?:downloadstring|downloadfile)\s*\(", re.I),
    re.compile(r"\b(?:set-itemproperty|new-itemproperty|sc\s+config|net\s+user)\b", re.I),
    re.compile(r"(?<!\d)>(?!>)\s*[^&|;\s]", re.I),
)
_SCRIPT_WRITE = (
    re.compile(r"\bopen\s*\([^\n]{0,300},\s*['\"]?(?:w|a|x|wb|ab|xb)['\"]?", re.I),
    re.compile(r"\b(?:writeFileSync|appendFileSync|createWriteStream)\s*\(", re.I),
    re.compile(r"\b(?:fs\.writeFile|fs\.appendFile|writeFile)\s*\(", re.I),
)

def _split_commands(command: str) -> list[tuple[str, int]]:
    """Split command chains outside quotes and comments, retaining line numbers."""
    parts: list[tuple[str, int]] = []
    buffer: list[str] = []
    quote = ""
    escaped = False
    line = 1
    start_line = 1
    index = 0
    while index < len(command):
        char = command[index]
        if char == "\n":
            line += 1
        if quote:
            buffer.append(char)
            if escaped:
                escaped = False
            elif char == "\\" and quote != chr(96):
                escaped = True
            elif char == quote:
                quote = ""
            index += 1
            continue
        if char in _QUOTES:
            quote = char
            buffer.append(char)
            index += 1
            continue
        if char == "#" and (not buffer or buffer[-1].isspace()):
            while index < len(command) and command[index] != "\n":
                index += 1
            continue
        boundary = char in {";", "|", "\n"}
        if char == "&" and index + 1 < len(command) and command[index + 1] == "&":
            boundary = True
        if boundary:
            segment = "".join(buffer).strip()
            if segment:
                parts.append((segment, start_line))
            if char == "&":
                index += 1
            buffer = []
            index += 1
            start_line = line
            if len(parts) >= MAX_SEGMENTS:
                break
            continue
        buffer.append(char)
        index += 1
    tail = "".join(buffer).strip()
    if tail and len(parts) < MAX_SEGMENTS:
        parts.append((tail, start_line))
    return parts[:MAX_SEGMENTS]

def _tokens(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=False)
    except ValueError:
        return segment.replace('"', " ").replace("'", " ").split()

def _head(tokens: list[str]) -> tuple[str, list[str]]:
    remaining = list(tokens)
    while remaining and remaining[0].casefold() in {"sudo", "call", "&", "env"}:
        remaining.pop(0)
    if not remaining:
        return "", []
    head = remaining[0].replace("\\", "/").rsplit("/", 1)[-1].casefold()
    return head, remaining

def _decode_encoded_powershell(tokens: list[str]) -> str:
    for index, token in enumerate(tokens[:-1]):
        if token.casefold() in {"-encodedcommand", "-enc", "-e"}:
            try:
                decoded = base64.b64decode(tokens[index + 1], validate=True)
                return decoded.decode("utf-16-le", errors="strict")[:MAX_COMMAND_CHARS]
            except (ValueError, UnicodeError):
                return "[unreadable encoded PowerShell command]"
    return ""

def _embedded_code(tokens: list[str]) -> str:
    if not tokens:
        return ""
    head = tokens[0].replace("\\", "/").rsplit("/", 1)[-1].casefold()
    interpreters = {"python", "python.exe", "python3", "python3.exe", "py",
                    "node", "node.exe", "powershell", "powershell.exe",
                    "pwsh", "pwsh.exe", "cmd", "cmd.exe", "sh", "bash"}
    if head not in interpreters:
        return ""
    encoded = _decode_encoded_powershell(tokens)
    if encoded:
        return encoded
    for index, token in enumerate(tokens[:-1]):
        if token.casefold() in {"-c", "-command", "/c", "-encodedcommand", "-enc", "-e"}:
            return tokens[index + 1][:MAX_COMMAND_CHARS]
    return ""

def _classify_segment(segment: str, line: int) -> list[RiskFinding]:
    tokens = _tokens(segment)
    head, _args = _head(tokens)
    if not head:
        return []
    if head in {"echo", "echo.exe", "write-output", "write-host", "printf", "print"}:
        return []

    normalized = " ".join(tokens)
    level = ""
    rule = ""
    reason = ""
    if head in _CRITICAL or any(pattern.search(normalized) for pattern in _CRITICAL_PATTERNS):
        level, rule, reason = "critical", "system-destruction", (
            "الأمر قد يغيّر إعدادات الإقلاع أو الأقراص أو يحذف نظام التشغيل؛ تم حظره."
        )
    elif head in _DESTRUCTIVE or any(pattern.search(normalized) for pattern in _DESTRUCTIVE_PATTERNS):
        level, rule, reason = "destructive", "destructive-operation", (
            "الأمر يتضمن حذفًا أو استبدالًا أو تغييرًا غير قابل للتراجع بسهولة."
        )
    elif head in _CAUTION or any(pattern.search(normalized) for pattern in _CAUTION_PATTERNS):
        level, rule, reason = "caution", "system-change", (
            "الأمر قد يثبت برنامجًا أو يغيّر إعدادات أو يكتب في ملفات النظام."
        )

    embedded = _embedded_code(tokens)
    embedded_critical = bool(embedded) and (
        any(pattern.search(embedded) for pattern in _CRITICAL_PATTERNS)
        or re.search(
            r"\b(?:format\s+[a-z]:|diskpart|bcdedit|mbr2gpt|clear-disk|"
            r"remove-partition|initialize-disk)\b",
            embedded,
            re.I,
        )
    )
    if embedded_critical:
        level, rule, reason = "critical", "embedded-system-destruction", (
            "السكريبت المضمن يحتوي على أمر قد يدمّر النظام أو الأقراص؛ تم حظره."
        )
    elif embedded and any(pattern.search(embedded) for pattern in _DESTRUCTIVE_PATTERNS):
        if level != "critical":
            level, rule, reason = "destructive", "embedded-destructive-code", (
                "السكريبت المضمن يحتوي على عملية حذف أو تعديل ملفات."
            )
    elif embedded and any(pattern.search(embedded) for pattern in _SCRIPT_WRITE):
        if level not in {"critical", "destructive"}:
            level, rule, reason = "caution", "embedded-file-write", (
                "السكريبت المضمن يكتب أو يضيف إلى ملف."
            )
    elif embedded and re.search(r"\b(?:eval|exec|invoke-expression|iex)\b", embedded, re.I):
        if level not in {"critical", "destructive"}:
            level, rule, reason = "caution", "embedded-dynamic-code", (
                "السكريبت المضمن ينفّذ نصًا برمجيًا ديناميكيًا."
            )

    if not level:
        return []
    return [RiskFinding(level, rule, reason, line, segment[:180])]

def classify_command(command: str) -> dict:
    """Classify without execution; critical operations are fail-closed."""
    value = str(command or "")
    if len(value) > MAX_COMMAND_CHARS:
        findings = [{
            "level": "critical", "rule": "command-too-long",
            "reason": "تجاوز الأمر الحد الأقصى للتحليل؛ رُفض احترازيًا.",
            "line": 1, "excerpt": value[:120],
        }]
        return {"level": "critical", "blocked": True, "requires_confirmation": True,
                "summary": "الأمر أطول من الحد الآمن للتحليل.", "findings": findings}
    if "\x00" in value:
        findings = [{
            "level": "critical", "rule": "nul-byte",
            "reason": "المحارف الصفرية غير مسموح بها.", "line": 1, "excerpt": "",
        }]
        return {"level": "critical", "blocked": True, "requires_confirmation": True,
                "summary": "الأمر يحتوي على محرف غير صالح.", "findings": findings}

    segments = _split_commands(value)
    if len(segments) >= MAX_SEGMENTS:
        findings = [{
            "level": "critical", "rule": "too-many-command-segments",
            "reason": "تجاوز الأمر حد تفريع الأوامر؛ رُفض احترازيًا.",
            "line": 1, "excerpt": value[:120],
        }]
        return {"level": "critical", "blocked": True, "requires_confirmation": True,
                "summary": "الأمر يحتوي على تفريعات أكثر من الحد الآمن للتحليل.",
                "findings": findings}

    findings: list[RiskFinding] = []
    for segment, line in segments:
        findings.extend(_classify_segment(segment, line))
        if len(findings) >= MAX_FINDINGS:
            break
    rank = {"safe": 0, "caution": 1, "destructive": 2, "critical": 3}
    level = max((item.level for item in findings), key=lambda item: rank[item], default="safe")
    summaries = {
        "safe": "لم يتم اكتشاف نمط تغيير خطير؛ تظل موافقة VEIO المركزية مطلوبة.",
        "caution": "الأمر قد يغيّر النظام أو الملفات؛ يلزم فحص وموافقة VEIO المركزية.",
        "destructive": "الأمر يتضمن عملية مدمّرة؛ لا يُنفذ دون موافقة صريحة ومحددة.",
        "critical": "تم حظر الأمر لأنه قد يدمّر النظام أو إعدادات الإقلاع أو الأقراص.",
    }
    return {
        "level": level,
        "blocked": level == "critical",
        "requires_confirmation": True,
        "summary": summaries[level],
        "findings": [asdict(item) for item in findings[:MAX_FINDINGS]],
    }
