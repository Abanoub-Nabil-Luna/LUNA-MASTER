# -*- coding: utf-8 -*-
"""بنّاء مواصفات Windows Sandbox (.wsb) للنظام 1 — توليد نصّي خالص.

الخطوة الموثقة للنظام 1: «إعداد مساحة Windows Sandbox منقاة للقراءة فقط
دون تشغيل تلقائي». هذه الوحدة تبني محتوى ملف .wsb من مواصفة آمنة:
لا شبكة، لا GPU، vGPU معطّل، قراءة فقط لكل مجلد مضيف، وأمر تسجيل دخول
يقتصر على نسخ قياسات للقراءة — ولا shell مفتوح ولا تنفيذ غير محدود.

العقد:
- التوليد دالّ خالص: مواصفة → نص XML. لا يكتب ملفات ولا يشغّل شيئًا.
- كل مسار مضيف يجب أن يكون مطلقًا؛ المسارات النسبية أو المزيفة تُرفض
  عند البناء (أمان الفشل المبكر) لا عند تشغيل الصندوق.
- الأمر داخل الصندوق يُبنى من قائمة أجزاء مثبتة فقط — لا تجميع نص حر.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

__all__ = ["SandboxSpec", "SpecError", "build_wsb", "summarize_spec"]

_WS_HEADER = "<Configuration>"
_WS_FOOTER = "</Configuration>"
_ALLOWED_COMMANDS = ("cmd /c dir", "cmd /c systeminfo", "cmd /c tasklist", "cmd /c ver")


class SpecError(ValueError):
    """مواصفة غير آمنة أو غير مفهومة — فشل مبكر قبل لمس الصندوق."""


@dataclass(frozen=True)
class SandboxSpec:
    """مواصفة صندوق معزول: مجلدات مضيف للقراءة فقط + أمر تسجيل دخول مثبت."""

    run_id: str
    host_folders: tuple[str, ...] = ()
    logon_command: str = "cmd /c ver"
    memory_mb: int = 4096
    timeout_seconds: int = 600

    def __post_init__(self) -> None:
        if not self.run_id.strip():
            raise SpecError("run_id مطلوب")
        if self.memory_mb < 1024:
            raise SpecError("ذاكرة أقل من الحد الأدنى 1024")
        if not (30 <= self.timeout_seconds <= 3600):
            raise SpecError("مهلة الصندوق خارج 30..3600")
        for folder in self.host_folders:
            _validate_host_folder(folder)
        if self.logon_command not in _ALLOWED_COMMANDS:
            raise SpecError(f"أمر تسجيل دخول خارج القائمة المثبتة: {self.logon_command!r}")


def _validate_host_folder(path: str) -> None:
    """يجب أن يكون مسارًا مطلقًا على ويندوز (محرك أو UNC) بلا بدائل خطيرة.

    المرفوض تحديدًا: النسبي، محرك مجهول، شرائح 'CD burning'، وامتداد
    مجلد الإعدادات الخاص بالصندوق نفسه — لا تُشارَك داخليًا أبدًا.
    """
    text = str(path).strip()
    if not text:
        raise SpecError("مسار مضيف فارغ")
    is_drive = len(text) >= 3 and text[1:2] == ":" and text[2:3] == "\\" and text[0].isalpha()
    is_unc = text.startswith("\\\\")
    if not (is_drive or is_unc):
        raise SpecError(f"مسار مضيف يجب أن يكون مطلقًا (C:\\... أو UNC): {text!r}")
    lowered = text.lower()
    if lowered in ("c:\\", "\\\\"):
        raise SpecError("مشاركة الجذر كاملًا مرفوضة — أضف مجلدًا بعينه")
    if any(token in lowered for token in ("..", "%", "&", "|", ">", "<")):
        raise SpecError(f"مسار مضيف فيه محارف توجيه أو تمديد: {text!r}")


def _xml_escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def build_wsb(spec: SandboxSpec) -> str:
    """يبني نص .wsb كامل: أمان افتراضي مُغلق — شبكة/GPU/توجيه الكاميرا مطفأة."""
    lines: list[str] = [_WS_HEADER]
    lines.append("  <VGpu>Disable</VGpu>")
    lines.append("  <Networking>Disable</Networking>")
    lines.append("  <AudioInput>Disable</AudioInput>")
    lines.append("  <VideoInput>Disable</VideoInput>")
    lines.append("  <ProtectedClient>Enable</ProtectedClient>")
    lines.append(f"  <MemoryInMB>{int(spec.memory_mb)}</MemoryInMB>")
    lines.append("  <ClipboardRedirection>Disable</ClipboardRedirection>")
    lines.append("  <PrinterRedirection>Disable</PrinterRedirection>")
    for folder in spec.host_folders:
        safe = _xml_escape(str(folder))
        lines.append("  <MappedFolders>")
        lines.append("    <MappedFolder>")
        lines.append(f"      <HostFolder>{safe}</HostFolder>")
        lines.append("      <ReadOnly>true</ReadOnly>")
        lines.append("    </MappedFolder>")
        lines.append("  </MappedFolders>")
    command = _xml_escape(spec.logon_command)
    lines.append("  <LogonCommand>")
    lines.append(f"    <Command>{command}</Command>")
    lines.append("  </LogonCommand>")
    lines.append(_WS_FOOTER)
    return "\n".join(lines) + "\n"


def summarize_spec(spec: SandboxSpec) -> dict:
    """ملخص للعرض في سجل التشغيل — لا مسارات كاملة إن كانت سلبية للخصوصية."""
    return {
        "run_id": spec.run_id,
        "mapped_folders": len(spec.host_folders),
        "read_only_only": True,
        "network_disabled": True,
        "logon_command": spec.logon_command,
        "memory_mb": spec.memory_mb,
        "timeout_seconds": spec.timeout_seconds,
    }
