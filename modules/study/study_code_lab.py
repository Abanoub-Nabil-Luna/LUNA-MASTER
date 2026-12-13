# -*- coding: utf-8 -*-
"""مختبر البرمجة العملي — تنفيذ كود الطالب في عملية منفصلة معزولة (قسم 10.4).

قواعد الأمان المعتمدة من المواصفة:
- كود الطالب لا يُنفَّذ داخل عملية VEIO إطلاقًا: عملية بايثون منفصلة
  بالوضع المعزول `-I` (بلا site-packages للمستخدم ولا متغيرات البيئة)،
  بلا stdin، والمخرجات مقيدة بعدد أحرف أقصى.
- حدود زمن صارم (kill عند التجاوز)، وعلى لينكس حدود CPU وذاكرة وملف عبر
  resource.setrlimit داخل العملية الفرعية نفسها قبل تشغيل الكود.
- الميزة **معطلة افتراضيًا**: التفعيل بأمر صريح من المستخدم بعد عرض ما
  يُفرض وما لا يُفرض من حدود بصدق (عزل نظام التشغيل الكامل للملفات
  والشبكة يحتاج مسار Docker الاختياري، وهو غير مفروض هنا).
- التصحيح ميكانيكي بمطابقة المخرجات المطلوبة — معلن أنه ميكانيكي،
  ولا يُسجل شيء عن الطالب خارج ملف الحالة المحلي.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

MAX_OUTPUT_CHARS = 4000
MAX_CODE_CHARS = 8000
DEFAULT_TIMEOUT_SECONDS = 6
SUBMISSIONS_MAX = 100


class CodeLabError(Exception):
    pass


BUILT_IN_EXERCISES = (
    {"id": "ex1", "title": "أول برنامج", "topic": "أساسيات بايثون",
     "prompt": "اكتب برنامجًا يطبع بالضبط: مرحلًا بالبرمجة",
     "starter": "# اكتب كودك هنا\n",
     "expected_output": "مرحلًا بالبرمجة", "hints": ["استخدم print()"]},
    {"id": "ex2", "title": "مجموع قائمة", "topic": "قوائم وحلقات",
     "prompt": "اطبع مجموع الأرقام من 1 إلى 100 (رقم واحد فقط).",
     "starter": "numbers = range(1, 101)\n",
     "expected_output": "5050", "hints": ["استخدم sum() أو حلقة"]},
    {"id": "ex3", "title": "أكبر عدد", "topic": "شروط",
     "prompt": "المتغيران a و b معرفان في بداية الكود — اطبع الأكبر بينهما.",
     "starter": "a = 17\nb = 42\n",
     "expected_output": "42", "hints": ["استخدم if أو max()"]},
    {"id": "ex4", "title": "جدول الضرب", "topic": "حلقات",
     "prompt": "اطبع جدول ضرب 5 من 1 إلى 3، كل سطر بالشكل: 5 × 1 = 5",
     "starter": "n = 5\n",
     "expected_output": "5 × 1 = 5\n5 × 2 = 10\n5 × 3 = 15",
     "hints": ["استخدم حلقة for مع range(1, 4)"]},
)


def _normalize_output(text: str) -> str:
    lines = [line.rstrip() for line in str(text).replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


class CodeLab:
    """مختبر كود معزول بحالة محلية داخل study_data/code_labs."""

    def __init__(self, project_dir: str | Path):
        self.root = Path(project_dir).resolve() / "study_data" / "code_labs"
        self.root.mkdir(parents=True, exist_ok=True)
        self.state_path = self.root / "state.json"
        self.runs_dir = self.root / "runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- الحالة
    def _state(self) -> dict:
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
        return {"enabled": False, "submissions": []}

    @staticmethod
    def _public(exercise: dict) -> dict:
        """عرض التمرين للطالب: بلا المخرجات المطلوبة (الإجابة)."""
        return {k: v for k, v in exercise.items() if k != "expected_output"}

    def _save_state(self, state: dict) -> None:
        tmp = self.state_path.with_suffix(f".tmp-{uuid.uuid4().hex[:8]}")
        tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.state_path)

    def set_enabled(self, enabled: bool) -> dict:
        state = self._state()
        state["enabled"] = bool(enabled)
        state["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
        self._save_state(state)
        return state

    def status(self) -> dict:
        state = self._state()
        return {"enabled": bool(state.get("enabled")),
                "exercises": [self._public(e) for e in BUILT_IN_EXERCISES],
                "submissions": len(state.get("submissions", [])),
                "limits": self._limits_notice()}

    @staticmethod
    def _limits_notice() -> str:
        if sys.platform == "win32":
            return ("عملية منفصلة (Python -I معزول) + مهلة قتل صارمة + قص المخرجات. "
                    "حدود الذاكرة/CPU الصارمة وعزل الملفات والشبكة بالكامل يحتاج مسار "
                    "العزل الاختياري (Docker) — غير مفروض على ويندوز بعد.")
        return ("عملية منفصلة (Python -I معزول) + مهلة قتل صارمة + قص المخرجات + "
                "حدود CPU وذاكرة وحجم ملف عبر rlimit داخل العملية الفرعية. "
                "عزل الملفات والشبكة على مستوى النظام يحتاج مسار Docker الاختياري.")

    # ---------------------------------------------------------------- التمارين
    def list_exercises(self) -> list[dict]:
        return [self._public(e) for e in BUILT_IN_EXERCISES]

    def _raw_exercise(self, exercise_id: str) -> dict:
        wanted = str(exercise_id or "").strip().lower()
        exercise = next((e for e in BUILT_IN_EXERCISES if e["id"] == wanted), None)
        if not exercise:
            raise CodeLabError("التمرين غير معروف — اعرض التمارين بـ: مختبر البرمجة.")
        return exercise

    def get_exercise(self, exercise_id: str) -> dict:
        return self._public(self._raw_exercise(exercise_id))

    # ---------------------------------------------------------------- التنفيذ
    def run_submission(self, exercise_id: str, code: str, *,
                       timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS) -> dict:
        import luna_gate
        luna_gate.require('code_lab', 'تشغيل كود الطالب في عملية معزولة', origin='user')
        state = self._state()
        if not state.get("enabled"):
            raise CodeLabError("مختبر البرمجة معطل — فعّله أولًا بـ: تفعيل مختبر البرمجة "
                               "(سيتم عرض حدود الأمان الحقيقية قبل التشغيل).")
        exercise = self._raw_exercise(exercise_id)
        code = str(code or "").strip()
        if not code:
            raise CodeLabError("الكود فارغ — اكتب حلًا ثم أرسله.")
        if len(code) > MAX_CODE_CHARS:
            raise CodeLabError(f"الكود أطول من الحد المسموح ({MAX_CODE_CHARS} حرف).")

        started = time.monotonic()
        run_id = uuid.uuid4().hex[:12]
        script = self.runs_dir / f"{exercise['id']}_{run_id}.py"
        script.write_text(code, encoding="utf-8")
        try:
            result = self._execute(script, timeout_seconds)
        finally:
            try:
                script.unlink()
            except OSError:
                pass
        duration_ms = int((time.monotonic() - started) * 1000)

        passed = (result["exit_code"] == 0
                  and _normalize_output(result["stdout"]) == _normalize_output(exercise["expected_output"]))
        record = {"id": run_id, "exercise": exercise["id"], "passed": passed,
                  "exit_code": result["exit_code"], "timed_out": result["timed_out"],
                  "duration_ms": duration_ms,
                  "created_at": datetime.now().astimezone().isoformat(timespec="seconds")}
        submissions = list(state.get("submissions", [])) + [record]
        state["submissions"] = submissions[-SUBMISSIONS_MAX:]
        self._save_state(state)

        return {"exercise": self._public(exercise), "passed": passed,
                "expected_output": exercise["expected_output"],
                "stdout": result["stdout"][:MAX_OUTPUT_CHARS],
                "stderr": result["stderr"][:MAX_OUTPUT_CHARS],
                "timed_out": result["timed_out"], "duration_ms": duration_ms,
                "run_id": run_id, "grading": "ميكانيكي بمطابقة المخرجات المطلوبة"}

    def _execute(self, script: Path, timeout_seconds: int) -> dict:
        preexec = self._posix_limits if sys.platform != "win32" else None
        process = subprocess.Popen(
            [sys.executable, "-I", "-S", str(script)],
            cwd=self.runs_dir, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            preexec_fn=preexec, start_new_session=True)
        try:
            stdout, stderr = process.communicate(timeout=max(1, int(timeout_seconds)))
            return {"exit_code": process.returncode,
                    "stdout": stdout.decode("utf-8", errors="replace"),
                    "stderr": stderr.decode("utf-8", errors="replace"),
                    "timed_out": False}
        except subprocess.TimeoutExpired:
            self._kill_tree(process)
            stdout, stderr = process.communicate()
            return {"exit_code": -1,
                    "stdout": stdout.decode("utf-8", errors="replace"),
                    "stderr": stderr.decode("utf-8", errors="replace"),
                    "timed_out": True}

    @staticmethod
    def _kill_tree(process: subprocess.Popen) -> None:
        try:
            if sys.platform != "win32" and process.pid:
                import signal
                os.killpg(os.getpgid(process.pid), signal.SIGKILL)
            else:
                process.kill()
        except (OSError, ProcessLookupError):
            try:
                process.kill()
            except OSError:
                pass

    @staticmethod
    def _posix_limits() -> None:  # pragma: no cover - يعمل داخل العملية الفرعية
        import resource
        cpu = DEFAULT_TIMEOUT_SECONDS + 4
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
        mem = 256 * 1024 * 1024
        for limit in (resource.RLIMIT_AS, resource.RLIMIT_DATA):
            try:
                resource.setrlimit(limit, (mem, mem))
            except (ValueError, OSError):
                pass
        try:
            resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
        except (ValueError, OSError):
            pass
