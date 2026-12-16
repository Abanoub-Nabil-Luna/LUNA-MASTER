# -*- coding: utf-8 -*-
"""دورة patch→build→test كاملة معزولة داخل Windows Sandbox — نظام #1 (software_engineer).

يجمع في بيئة واحدة موثقة: تطبيق رقعة موحّدة عبر loky_patch (بوابة authorize + نسخة
احتياطية + كتابة ذرية)، ثم فحص بناء (compileall)، ثم تشغيل pytest — والتنفيذ الفعلي
للبناء والاختبار داخل ضيف Windows Sandbox فقط (مدخلات read-only، مخرجات في مجلد
مخصص، شبكة معطلة في إعداد الضيف). بلا Windows Sandbox: الخطة والأوامر تُوثَّق
وتُرجع الحالة sandbox_unavailable بدل أي تنفيذ على المضيف — العزل الذي لا يُطبَّق
ليس خيارًا ثالثًا، ولا يُرفع أي نظام إلى verified بلا تشغيل حقيقي على Windows.

مفعّل صراحةً عبر LUNA_COMPUTER_SANDBOX=1 (نفس بوابة SandboxShellRunner).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

CYCLE_ENV_FLAG = "LUNA_COMPUTER_SANDBOX"

# الأوامر المسموح تشغيلها كأوامر ضيف في هذه الدورة — قائمة مغلقة، لا shell عام.
_ALLOWED_PROGRAMS = {"python", "py"}


class SandboxTestCycleError(ValueError):
    """أمر أو مسار أو إعداد غير صالح لدورة الاختبار المعزولة."""


@dataclass
class CycleStep:
    name: str
    command: str = ""
    session_id: str = ""
    status: str = "pending"  # pending | ok | failed | skipped | sandbox_unavailable
    detail: dict = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "command": self.command, "session_id": self.session_id,
                "status": self.status, "detail": self.detail}


def _validate_token(value: str, kind: str) -> str:
    """رمز واحد آمن لمسار أو وسيط أمر ضيف: بلا محارف shell ولا هروب مسارات."""
    token = str(value).strip().strip('"')
    if not token or token.startswith("-") and kind == "path":
        raise SandboxTestCycleError(f"مسار غير صالح ({kind}): {value!r}")
    forbidden = set(';&|<>()$') | {chr(96)} | set('{}[]!~*?"') | {"'", "\n", "\r", "\t"}
    if any(ch in forbidden for ch in token):
        raise SandboxTestCycleError(f"محارف shell مرفوضة في {kind}: {value!r}")
    parts = token.replace("\\", "/").split("/")
    if any(p == ".." for p in parts):
        raise SandboxTestCycleError(f"هروب مسار مرفوض في {kind}: {value!r}")
    return token


def _validate_python_exe(python_exe: str) -> str:
    token = str(python_exe).strip()
    base = token.split("/")[-1].split("\\")[-1]
    if base.endswith(".exe"):
        base = base[:-4]
    if base not in _ALLOWED_PROGRAMS:
        raise SandboxTestCycleError(f"برنامج غير مسموح في الدورة: {python_exe!r} — المسموح {sorted(_ALLOWED_PROGRAMS)}")
    return _validate_token(token, "python_exe")


def validate_guest_command(command: str) -> str:
    """يتحقق من سطر أمر الضيف عبر مدقق LunaWindowsSandbox نفسه — بلا إعادة تنفيذ للقواعد."""
    from modules.core.agents.luna_windows_sandbox import LunaWindowsSandbox
    return LunaWindowsSandbox._validate_command(command)


def build_compile_command(python_exe: str, changed_files: list[str]) -> str:
    """أمر بناء واحد داخل الضيف: compileall للملفات المتغيرة بعد الرقعة."""
    py = _validate_python_exe(python_exe)
    if not changed_files:
        raise SandboxTestCycleError("لا ملفات متغيرة لأمر البناء — مرّر مسارات أو احذف خطوة البناء")
    files = " ".join(_validate_token(f, "path") for f in changed_files)
    return f"{py} -m compileall -q {files}"


def build_pytest_command(python_exe: str, test_paths: list[str], pytest_args: list[str] | None = None) -> str:
    """أمر اختبار واحد داخل الضيف: pytest على مسارات محددة فقط."""
    py = _validate_python_exe(python_exe)
    if not test_paths:
        raise SandboxTestCycleError("لا مسارات اختبار — الدورة لا تشغّل pytest بلا نطاق صريح")
    tests = " ".join(_validate_token(t, "path") for t in test_paths)
    args = " ".join(_validate_token(a, "pytest_arg") for a in (pytest_args or []))
    return f"{py} -m pytest {tests} {args} -q".replace("  ", " ").strip()


def plan_sandbox_test_cycle(
    changed_files: list[str], test_paths: list[str], *,
    pytest_args: list[str] | None = None, python_exe: str = "python",
    patch: dict[str, str] | None = None,
) -> dict[str, Any]:
    """خطة موثقة للدورة: ترتيب الخطوات والأوامر النهائية بعد التحقق — بلا أي تنفيذ.

    patch اختياري بالشكل {"relative_path": ..., "patch_text": ...} وتُطبَّق عبر
    loky_patch.apply_project_patch داخل run_sandbox_test_cycle فقط.
    """
    steps: list[dict[str, Any]] = []
    if patch:
        rel = _validate_token(patch.get("relative_path", ""), "relative_path")
        if not (patch.get("patch_text") or "").strip():
            raise SandboxTestCycleError("رقعة فارغة — احذف خطوة patch أو مرّر patch_text")
        steps.append({"name": "patch", "command": "", "status": "planned",
                      "detail": {"relative_path": rel, "mechanism": "loky_patch.apply_project_patch (authorize + backup + atomic)"}})
    if changed_files:
        cmd = build_compile_command(python_exe, list(changed_files))
        validate_guest_command(cmd)
        steps.append({"name": "build", "command": cmd, "status": "planned", "detail": {"runs_in": "windows-sandbox-guest"}})
    if test_paths:
        cmd = build_pytest_command(python_exe, list(test_paths), pytest_args)
        validate_guest_command(cmd)
        steps.append({"name": "test", "command": cmd, "status": "planned", "detail": {"runs_in": "windows-sandbox-guest"}})
    if not steps:
        raise SandboxTestCycleError("خطة فارغة: لا patch ولا build ولا test")
    return {
        "cycle": "patch-build-test",
        "enabled_by": f"{CYCLE_ENV_FLAG}=1",
        "isolation": {"guest": "Windows Sandbox", "workspace_input": "read-only snapshot",
                      "host_writable": "output folder فقط", "network": "disabled (wsb NetworkingMode=Disable)"},
        "steps": steps,
        "status": "planned",
        "note": "التنفيذ الفعلي على Windows Pro/Enterprise/Education فقط؛ على غيره تبقى الخطة توثيقًا وترجع sandbox_unavailable.",
    }


def run_sandbox_test_cycle(
    project_root: str | Path,
    sandbox: Any, *,
    changed_files: list[str] | None = None,
    test_paths: list[str] | None = None,
    pytest_args: list[str] | None = None,
    python_exe: str = "python",
    patch: dict[str, str] | None = None,
    authorize: Callable[[], None] | None = None,
    workspace: str | Path | None = None,
    enabled: bool | None = None,
) -> dict[str, Any]:
    """تنفيذ الدورة: patch (اختياري) → build → test داخل ضيف Sandbox (جلسة لكل خطوة).

    sandbox: كائن LunaWindowsSandbox (أو بديل متوافق بprepare/collect_result/status).
    بلا تمكين أو بلا Sandbox تُرصد الخطوات sandbox_unavailable ولا يُنفَّذ شيء على
    المضيف. authorize مطلوب مع patch — فشل أي خطوة يوقف التي تليها.
    """
    root = Path(project_root).expanduser().resolve()
    plan = plan_sandbox_test_cycle(list(changed_files or []), list(test_paths or []),
                                   pytest_args=pytest_args, python_exe=python_exe, patch=patch)
    if enabled is None:
        enabled = os.environ.get(CYCLE_ENV_FLAG) == "1"
    run_steps: list[CycleStep] = [CycleStep(name=p["name"], command=p.get("command", "")) for p in plan["steps"]]

    aborted = False

    def _finish(step: CycleStep, status: str, **detail: Any) -> None:
        step.status = status
        step.detail.update(detail)

    for step in run_steps:
        if aborted:
            step.status = "skipped"
            step.detail["reason"] = "خطوة سابقة فشلت — تُوقف الدورة"
            continue
        if step.name == "patch":
            if patch is None:
                continue
            if authorize is None:
                _finish(step, "failed", error="patch بلا بوابة authorize مرفوض — loky_patch يتطلب authorization callback")
                aborted = True
                continue
            try:
                from modules.core.features.loky_patch import apply_project_patch
                result = apply_project_patch(root, patch["relative_path"], patch["patch_text"], authorize,
                                             description="sandbox_test_cycle.patch")
                _finish(step, "ok", applied=result)
            except Exception as exc:  # loky_patch رفض الرقعة — أمانه هو الرفض
                _finish(step, "failed", error=f"{type(exc).__name__}: {exc}")
                aborted = True
            continue
        # build / test — تنفيذ ضيف فقط
        if not enabled:
            _finish(step, "sandbox_unavailable", reason=f"الدورة غير مفعلة ({CYCLE_ENV_FLAG}=1) — لا تنفيذ على المضيف")
            continue
        try:
            status_map = sandbox.status()
            if not status_map.get("available"):
                _finish(step, "sandbox_unavailable", reason=status_map.get("note", "Windows Sandbox غير متاح"))
                continue
        except Exception as exc:
            _finish(step, "sandbox_unavailable", reason=f"{type(exc).__name__}: {exc}")
            continue
        try:
            submitted = sandbox.prepare(workspace if workspace is not None else str(root), step.command)
            step.session_id = str(submitted.get("session_id", ""))
            step.status = "staged"
            collected = sandbox.collect_result(step.session_id)
            ok = bool(collected.get("ok", collected.get("passed", False)))
            step.status = "ok" if ok else "failed"
            step.detail["collected"] = {k: collected.get(k) for k in ("ok", "passed", "output", "error") if k in collected}
            if not ok:
                aborted = True
        except Exception as exc:
            _finish(step, "sandbox_unavailable", reason=f"{type(exc).__name__}: {exc}")

    statuses = {s.status for s in run_steps}
    if "failed" in statuses:
        cycle_status = "failed"
    elif statuses <= {"sandbox_unavailable", "skipped", "pending"}:
        cycle_status = "not_run"
    else:
        cycle_status = "ok"
    return {
        "cycle": "patch-build-test",
        "status": cycle_status,
        "enabled": bool(enabled),
        "steps": [s.as_dict() for s in run_steps],
        "plan_commands": [s.get("command") for s in plan["steps"] if s.get("command")],
        "note": ("لا يُرفع النظام إلى verified إلا باختبار حقيقي موثق داخل Sandbox على Windows."
                 if cycle_status != "ok" else "اكتملت الدورة داخل الضيف — راجع المخرجات قبل قبول الرقعة."),
    }


__all__ = [
    "SandboxTestCycleError", "CycleStep", "CYCLE_ENV_FLAG",
    "build_compile_command", "build_pytest_command", "validate_guest_command",
    "plan_sandbox_test_cycle", "run_sandbox_test_cycle",
]
