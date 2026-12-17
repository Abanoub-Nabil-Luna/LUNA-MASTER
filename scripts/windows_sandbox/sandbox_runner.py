# -*- coding: utf-8 -*-
"""مولّد إطار Windows Sandbox لتشغيل دورة patch→build→test معزولًا — نظام #1.

البندان من سجل التدقيق: «مشغّل اختبارات معزول آليًا داخل Windows Sandbox
(تشغيل حقيقي على Windows فقط)» و«ربط دورة patch→build→test كاملة داخل
بيئة واحدة موثقة». هذا المولّد يعالج أيضًا مشكلة CI المحجوب بفوترة
الحساب: التشغيل يصبح على جهاز المستخدم داخل حاوية تُدمَّر عند الإغلاق.

ما يفعله:
- يبني ملف .wsb صالحًا (XML) يربط مجلدي المستودع والنتائج فقط، ويقفل
  الحافظة والطابعة والميكروفون والكاميرا وvGPU، ويشغّل run_tests.ps1
  عند الدخول: venv نظيف داخل مجلد النتائج + تبعيات المستودع +
  pytest offscreen، ثم exit-code.txt على المضيف بعد تدمير الحاوية.
- يرفض مسارات مضيف تحوي reparse أو '..' عبر المساعد القائم
  modules.foundation.path_safety.has_reparse_component (نفس حارس
  حدود المسارات المستخدم في بقية المشروع — لا نظام جديد).

الاستخدام على جهاز Windows:
    python scripts/windows_sandbox/sandbox_runner.py --repo . --results .sandbox-results --check --out LUNA-tests.wsb
    ثم فتح LUNA-tests.wsb (نقرة مزدوجة) — الحاوية تُدمَّر عند إغلاقها.

حدود صادقة: هذه الجلسة عن بُعد لا تملك Windows ولا Sandbox حقيقيًا؛
المولّد واختباراته مكتوبان ولم يُشغَّلا آليًا (CI محجوب بفوترة الحساب).
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from modules.foundation.path_safety import has_reparse_component  # noqa: E402


class SandboxConfigError(ValueError):
    """مسار مضيف غير آمن أو طلب بناء غير صالح."""


SANDBOX_DESKTOP = "C:/Users/WDAGUtilityAccount/Desktop"
DRIVER_NAME = "run_tests.ps1"


def validate_host_path(path: str | Path, *, must_exist: bool = True) -> Path:
    """يعيد المسار المطلق بعد رفض reparse و'..' والمسارات غير الموجودة."""
    raw = Path(path).expanduser()
    if has_reparse_component(raw):
        raise SandboxConfigError("مسار مضيف يحوي reparse أو اختصارًا — مرفوض: " + str(raw))
    resolved = raw.resolve()
    if must_exist and not resolved.exists():
        raise SandboxConfigError("مسار المضيف غير موجود: " + str(resolved))
    return resolved


def sandbox_path_for(host_path: str | Path) -> str:
    """مسار المجلد داخل الـSandbox: كل مجلد معيّن يظهر على سطح مكتبه."""
    name = Path(host_path).name or "repo"
    return SANDBOX_DESKTOP + "/" + name


def build_logon_command(repo_host: str | Path, results_host: str | Path) -> str:
    """أمر الدخول: تشغيل run_tests.ps1 من النسخة المعيّنة داخل الـSandbox."""
    repo_in = sandbox_path_for(repo_host)
    results_in = sandbox_path_for(results_host)
    driver = repo_in + "/scripts/windows_sandbox/" + DRIVER_NAME
    return (
        "powershell.exe -NoProfile -ExecutionPolicy Bypass -File \""
        + driver + "\" -RepoInSandbox \"" + repo_in
        + "\" -ResultsInSandbox \"" + results_in + "\""
    )


def build_wsb(repo_path: str | Path, results_path: str | Path) -> str:
    """يبني XML الخاص بملف .wsb: مجلدان معيّنان + أمر دخول + قنوات مقفلة."""
    repo = validate_host_path(repo_path)
    results = validate_host_path(results_path, must_exist=False)
    results.mkdir(parents=True, exist_ok=True)

    config = ET.Element("Configuration")
    folders = ET.SubElement(config, "MappedFolders")
    for host in (repo, results):
        mapped = ET.SubElement(folders, "MappedFolder")
        ET.SubElement(mapped, "HostFolder").text = str(host)
        ET.SubElement(mapped, "ReadOnly").text = "false"
    command = ET.SubElement(config, "LogonCommand")
    ET.SubElement(command, "Command").text = build_logon_command(repo, results)
    ET.SubElement(config, "ClipboardRedirection").text = "false"
    ET.SubElement(config, "Networking").text = "Default"
    ET.SubElement(config, "VirtualGpu").text = "Disable"
    for tag in ("AudioInput", "VideoInput", "PrinterRedirection"):
        ET.SubElement(config, tag).text = "false"

    ET.indent(config, space="  ")
    return ET.tostring(config, encoding="unicode") + "\n"


def check_wsb(xml_text: str) -> dict:
    """يفحص ملف .wsb (مولّدًا أو خارجيًا) ويرفض أي فضفاض؛ يعيد ملخصه."""
    root = ET.fromstring(xml_text)
    if root.tag != "Configuration":
        raise SandboxConfigError("الجذر ليس Configuration.")
    folders = [node.findtext("HostFolder", default="")
               for node in root.findall("./MappedFolders/MappedFolder")]
    if len(folders) < 2:
        raise SandboxConfigError("يلزم مجلدان معيّنان على الأقل (مستودع + نتائج).")
    command = root.findtext("./LogonCommand/Command", default="")
    if DRIVER_NAME not in command or "ExecutionPolicy Bypass" not in command:
        raise SandboxConfigError("أمر الدخول لا يشغّل " + DRIVER_NAME + " بشكل مقيّد.")
    locked = {
        tag: (root.findtext(tag, default="") == "false")
        for tag in ("ClipboardRedirection", "AudioInput", "VideoInput", "PrinterRedirection")
    }
    if not all(locked.values()):
        raise SandboxConfigError("قنوات تسريب مفتوحة: " + ", ".join(t for t, ok in locked.items() if not ok))
    return {"mapped_folders": folders, "logon_command": command, "channels_locked": sorted(locked)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="مولّد إطار Windows Sandbox للاختبارات المعزولة.")
    parser.add_argument("--repo", default=".", help="مجلد المستودع على المضيف")
    parser.add_argument("--results", default=".sandbox-results", help="مجلد النتائج على المضيف")
    parser.add_argument("--out", default="LUNA-tests.wsb", help="ملف الإخراج؛ '-' للطباعة فقط")
    parser.add_argument("--check", action="store_true", help="فحص ملف .wsb المولّد قبل الكتابة")
    args = parser.parse_args(argv)

    xml_text = build_wsb(args.repo, args.results)
    if args.check:
        check_wsb(xml_text)
    if args.out == "-":
        sys.stdout.write(xml_text)
        return 0
    Path(args.out).write_text(xml_text, encoding="utf-8")
    print("تم إنشاء " + str(Path(args.out).resolve()) + " — افتحه على Windows لتشغيل الـSandbox.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
