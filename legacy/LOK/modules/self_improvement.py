import ast
import difflib
import json
import os
import shutil
import hashlib
import tempfile
from collections import Counter
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import QThread, Signal

try:
    from dotenv import load_dotenv
    from groq import Groq
except Exception:
    load_dotenv = None
    Groq = None


# ---------------------------------------------------------------------------
# حماية التعديل الذاتي
# ---------------------------------------------------------------------------
# ملفات الأمان والصلاحيات: لا يعدّلها الذكاء الاصطناعي تلقائيًا أبدًا.
# (التعديل اليدوي من المستخدم يظل ممكنًا.)
PROTECTED_FILES = frozenset({
    "lok_core.py",            # بوابة الصلاحيات وإيقاف الطوارئ وسجل التدقيق
    "self_improvement.py",    # هذا المحرك نفسه
    "computer_control.py",    # تشغيل البرامج
    "lok_capabilities.py",    # الحاسبة الآمنة وفاحص الملفات والمهارات
    "lok_partial_features.py",  # بوابات الصلاحيات ووضع الخصوصية
    "loky_foundation.py",     # الحوكمة والأدوات المسجلة
})

# أي استدعاء/استيراد من هذه القائمة يجب ألا يزيد بعد التعديل المقترح.
RISKY_CALLS = frozenset({
    "eval", "exec", "compile", "__import__", "os.system", "os.popen", "os.startfile",
    "os.remove", "os.unlink", "os.rmdir", "os.removedirs", "os.rename", "os.replace",
    "shutil.rmtree", "shutil.move", "pathlib.Path.unlink", "subprocess.run",
    "subprocess.Popen", "subprocess.call", "subprocess.check_call",
    "subprocess.check_output", "socket.socket", "ctypes.windll",
})
RISKY_IMPORTS = frozenset({"subprocess", "socket", "ctypes", "requests", "urllib",
                           "http", "ftplib", "smtplib", "pickle", "marshal"})


def _dotted_name(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def risk_signature(source):
    """عدّ الاستدعاءات والاستيرادات الحساسة في كود Python (تحليل ثابت بلا تنفيذ)."""
    found = Counter()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            name = _dotted_name(node.func)
            if name in RISKY_CALLS:
                found["call:" + name] += 1
            elif name.endswith((".unlink", ".rmtree")):
                found["call:" + name.rsplit(".", 1)[-1]] += 1
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in RISKY_IMPORTS:
                    found["import:" + alias.name.split(".")[0]] += 1
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in RISKY_IMPORTS:
                found["import:" + node.module.split(".")[0]] += 1
    return found


def introduced_risks(original, updated):
    """أسماء العمليات الحساسة التي زادت بعد التعديل (قائمة فارغة = لا زيادة)."""
    before, after = risk_signature(original), risk_signature(updated)
    return sorted(key for key, count in after.items() if count > before.get(key, 0))


class SelfImprovementEngine(QThread):
    status_changed = Signal(str)
    scan_completed = Signal(dict)
    error_occurred = Signal(str)

    def __init__(self, project_dir, knowledge_path=None):
        super().__init__()
        self.project_dir = Path(project_dir).resolve()
        self.knowledge_path = (
            Path(knowledge_path).resolve()
            if knowledge_path else self.project_dir / "knowledge.json"
        )
        self.data_dir = self.project_dir / "self_improvement_data"
        self.reports_dir = self.data_dir / "reports"
        self.sandbox_dir = self.data_dir / "sandbox"
        self.backups_dir = self.data_dir / "backups"
        self.suggestions_path = self.data_dir / "suggestions.json"
        self.history_path = self.data_dir / "history.json"
        self.stop_requested = False
        self.max_file_size = 1024 * 1024
        self.excluded_dirs = {
            "venv", ".venv", ".git", "__pycache__", "node_modules",
            "self_improvement_data"
        }
        self.excluded_files = {
            ".env", "user_profile.json", "memory.json", "reminders.json",
            "chat_history.json", "knowledge.json", "suggestions.json",
            "history.json"
        }
        self._prepare_directories()

    # إعداد المجلدات والبيانات
    def _prepare_directories(self):
        for directory in (self.data_dir, self.reports_dir, self.sandbox_dir, self.backups_dir):
            directory.mkdir(parents=True, exist_ok=True)
        if not self.suggestions_path.exists():
            self._save_json(self.suggestions_path, [])
        if not self.history_path.exists():
            self._save_json(self.history_path, [])

    def _load_json(self, path, default):
        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except Exception:
            return default

    def _save_json(self, path, data):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            fd, temp_name = tempfile.mkstemp(prefix=f".{path.stem}_", suffix=".tmp", dir=str(path.parent))
            temp_path = Path(temp_name)
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, path)
            temp_path = None
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def _record_history(self, event, details):
        history = self._load_json(self.history_path, [])
        if not isinstance(history, list):
            history = []
        history.append({"time": datetime.now().isoformat(timespec="seconds"), "event": event, "details": details})
        self._save_json(self.history_path, history[-1000:])

    # شرح المشكلات والحلول
    def explain_issue(self, issue_type, description):
        explanations = {
            "missing_docstring": {
                "title": "تحسين توثيق الكود",
                "problem": "هناك دالة في المشروع لا تحتوي على شرح يوضح وظيفتها. هذا يجعل فهم الكود وصيانته أصعب.",
                "solution": "إضافة وصف مختصر داخل الدالة يشرح وظيفتها دون تغيير طريقة عملها.",
                "benefit": "سيصبح الكود أسهل في القراءة والفهم والصيانة."
            },
            "long_line": {
                "title": "تحسين تنسيق الكود",
                "problem": "يوجد سطر طويل جدًا في الملف، مما قد يجعل قراءته ومراجعته أصعب.",
                "solution": "إعادة تنسيق السطر مع الحفاظ على نفس السلوك البرمجي.",
                "benefit": "كود أوضح وأسهل في القراءة والصيانة."
            },
            "syntax_error": {
                "title": "إصلاح خطأ في كتابة الكود",
                "problem": "تم اكتشاف خطأ في صياغة Python يمنع تحليل الملف بشكل صحيح.",
                "solution": "تحليل الخطأ وتصحيح صياغة الكود ثم اختبار الملف.",
                "benefit": "مساعدة الملف على العمل بشكل صحيح بعد الاختبار."
            },
            "inspection_error": {
                "title": "مراجعة ملف لم يكتمل فحصه",
                "problem": "واجه الفاحص مشكلة أثناء قراءة الملف ولم يتمكن من فحصه بالكامل.",
                "solution": "مراجعة ترميز الملف وصلاحية محتواه ثم إعادة الفحص.",
                "benefit": "تحسين دقة فحص المشروع."
            }
        }
        return explanations.get(issue_type, {
            "title": "مراجعة مشكلة في المشروع",
            "problem": str(description or "تم اكتشاف مشكلة تحتاج إلى مراجعة."),
            "solution": "تحليل المشكلة وتحديد سببها قبل اقتراح تعديل.",
            "benefit": "تحسين استقرار المشروع بعد التأكد من صحة الحل."
        })

    # فحص الملفات
    def _is_allowed_file(self, path):
        if path.name in self.excluded_files or path.suffix.lower() not in {".py", ".json", ".md", ".txt"}:
            return False
        if path.is_symlink():
            return False
        try:
            if path.stat().st_size > self.max_file_size:
                return False
        except OSError:
            return False
        return True

    def discover_files(self):
        files = []
        for root, dirs, filenames in os.walk(self.project_dir):
            dirs[:] = [d for d in dirs if d not in self.excluded_dirs]
            for filename in filenames:
                path = Path(root) / filename
                if self._is_allowed_file(path):
                    files.append(path)
        return files

    def inspect_python_file(self, path):
        result = {"file": str(path.relative_to(self.project_dir)), "valid": False, "issues": [], "functions": [], "classes": []}
        try:
            source = path.read_text(encoding="utf-8-sig")
            tree = ast.parse(source, filename=str(path))
            result["valid"] = True
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    result["functions"].append(node.name)
                    if not ast.get_docstring(node):
                        result["issues"].append({"type": "missing_docstring", "line": node.lineno,
                            "description": f"الدالة {node.name} لا تحتوي على توثيق."})
                elif isinstance(node, ast.ClassDef):
                    result["classes"].append(node.name)
            for number, line in enumerate(source.splitlines(), 1):
                if len(line) > 120:
                    result["issues"].append({"type": "long_line", "line": number,
                        "description": "السطر أطول من 120 حرفًا."})
        except SyntaxError as error:
            result["issues"].append({"type": "syntax_error", "line": error.lineno or 0, "description": error.msg})
        except Exception as error:
            result["issues"].append({"type": "inspection_error", "line": 0, "description": str(error)})
        return result

    def inspect_project(self):
        self.status_changed.emit("جاري فحص ملفات المشروع...")
        report = {"created_at": datetime.now().isoformat(), "project": str(self.project_dir),
                  "files_checked": 0, "python_files": [], "issues": [], "summary": {}}
        files = self.discover_files()
        for index, path in enumerate(files, 1):
            if self.stop_requested:
                break
            self.status_changed.emit(f"جاري فحص الملف {index} من {len(files)}...")
            report["files_checked"] += 1
            if path.suffix.lower() == ".py":
                result = self.inspect_python_file(path)
                report["python_files"].append(result)
                for issue in result["issues"]:
                    report["issues"].append({"file": result["file"], **issue})
        report["summary"] = {
            "total_files": report["files_checked"],
            "python_files": len(report["python_files"]),
            "valid_python_files": sum(1 for item in report["python_files"] if item["valid"]),
            "invalid_python_files": sum(1 for item in report["python_files"] if not item["valid"]),
            "total_issues": len(report["issues"]), "scan_stopped": self.stop_requested
        }
        filename = "report_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"
        self._save_json(self.reports_dir / filename, report)
        self._record_history("project_scan", report["summary"])
        return report

    # قاعدة المعرفة
    def read_knowledge(self):
        if not self.knowledge_path.exists():
            return []
        data = self._load_json(self.knowledge_path, [])
        if isinstance(data, list):
            return data[:100]
        if isinstance(data, dict):
            knowledge = data.get("knowledge", data.get("facts", data.get("items", [])))
            return knowledge[:100] if isinstance(knowledge, list) else []
        return []

    # إنشاء الاقتراحات
    def generate_suggestions(self, report):
        suggestions = []
        for issue in report.get("issues", []):
            issue_type = issue.get("type", "unknown")
            line = issue.get("line", 0)
            file_name = issue.get("file", "غير معروف")
            suggestion_id = hashlib.sha256((file_name + str(line) + issue_type).encode("utf-8")).hexdigest()[:16]
            explanation = self.explain_issue(issue_type, issue.get("description"))
            suggestions.append({
                "id": suggestion_id, "created_at": datetime.now().isoformat(timespec="seconds"),
                "file": file_name, "line": line, "issue": issue_type,
                "title": explanation["title"], "description": issue.get("description", ""),
                "problem_explanation": explanation["problem"], "proposed_change": explanation["solution"],
                "expected_benefit": explanation["benefit"], "status": "pending",
                "decision_at": None, "decision_note": None
            })
        existing = self._load_json(self.suggestions_path, [])
        if not isinstance(existing, list):
            existing = []
        existing_by_id = {item.get("id"): item for item in existing if isinstance(item, dict) and item.get("id")}
        for suggestion in suggestions:
            if suggestion["id"] not in existing_by_id:
                existing.append(suggestion)
        self._save_json(self.suggestions_path, existing)
        self._record_history("suggestions_generated", {"count": len(suggestions)})
        return existing

    def get_suggestions(self, status=None):
        suggestions = self._load_json(self.suggestions_path, [])
        if not isinstance(suggestions, list):
            return []
        if status is None:
            return suggestions
        return [item for item in suggestions if isinstance(item, dict) and item.get("status") == status]

    # تنفيذ الاقتراح عند قبوله
    def _safe_target(self, relative_path):
        raw_path = str(relative_path or "").strip()
        if not raw_path or "\x00" in raw_path:
            raise ValueError("مسار الاقتراح فارغ أو غير صالح.")
        rel = Path(raw_path)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("مسار الاقتراح غير آمن.")

        # Reject symlinks in every existing component to prevent an in-project
        # path from redirecting an automated write to another location.
        candidate = self.project_dir / rel
        current = self.project_dir
        for part in rel.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("رفضت حماية LOK المسار لأنه يحتوي على رابط رمزي (symlink).")

        target = candidate.resolve()
        if target == self.project_dir or self.project_dir not in target.parents:
            raise ValueError("مسار الملف خارج مجلد المشروع.")
        relative_target = target.relative_to(self.project_dir)
        if target.suffix.lower() != ".py" or not target.is_file():
            raise ValueError("التطبيق التلقائي متاح حاليًا لملفات Python الموجودة فقط.")
        if target.name in self.excluded_files or any(part in self.excluded_dirs for part in relative_target.parts):
            raise ValueError("هذا الملف مستثنى من التعديل التلقائي.")
        if len(relative_target.parts) == 1 and target.name in PROTECTED_FILES:
            raise ValueError(
                f"{target.name} ملف أمان أساسي؛ لا يُعدَّل تلقائيًا. عدّله يدويًا بعد مراجعتك."
            )
        if target.stat().st_size > self.max_file_size:
            raise ValueError("الملف أكبر من الحد المسموح للتعديل التلقائي.")
        return target

    def _make_ai_patch(self, target, suggestion):
        # Generate a small, line-scoped patch instead of rewriting the whole file.
        if load_dotenv:
            load_dotenv(self.project_dir / ".env", override=False)
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key or Groq is None:
            raise RuntimeError(
                "تعذر تشغيل التعديل بالذكاء الاصطناعي: تأكد من وجود GROQ_API_KEY في .env "
                "وتثبيت مكتبتي groq وpython-dotenv."
            )

        try:
            original = target.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as error:
            raise RuntimeError("ترميز الملف ليس UTF-8؛ لم يتم تعديل الملف.") from error

        lines = original.splitlines()
        if not lines:
            raise RuntimeError("الملف فارغ ولا توجد أسطر يمكن إصلاحها.")

        issue_line = suggestion.get("line", 1)
        try:
            issue_line = int(issue_line)
        except (TypeError, ValueError):
            issue_line = 1
        issue_line = max(1, min(issue_line, len(lines)))

        # نرسل جزءًا محليًا حول المشكلة لتقليل استهلاك التوكنات وتجنب إعادة كتابة الملف كله.
        radius = 35 if suggestion.get("issue") == "syntax_error" else 22
        window_start = max(1, issue_line - radius)
        window_end = min(len(lines), issue_line + radius)
        numbered_source = "\n".join(
            f"{number}: {lines[number - 1]}"
            for number in range(window_start, window_end + 1)
        )

        prompt = f'''You are a conservative Python repair engineer.
Fix ONLY the reported issue in the supplied numbered source window.
Do not change unrelated behavior, rename symbols, add features, access credentials,
run commands, delete files, or modify anything outside this window.
Return one valid JSON object only, with this exact shape:
{{"start_line": 10, "end_line": 12, "replacement": ["first replacement line", "second replacement line"]}}
Rules:
- start_line and end_line are absolute, 1-based line numbers from the supplied window.
- The replaced range MUST include the reported issue line ({issue_line}).
- Both line numbers must stay between {window_start} and {window_end}.
- replacement must be an array of plain source-code lines, without markdown fences.
- Use the smallest possible replacement. Preserve indentation and all unrelated lines.
- If the issue is a missing docstring, insert a concise accurate docstring without changing behavior.
- If the issue is a long line, reformat it without changing behavior.
- The final complete file must remain valid Python.

Issue type: {suggestion.get('issue')}
Issue line: {issue_line}
Issue description: {suggestion.get('description')}
Proposed change: {suggestion.get('proposed_change')}

Numbered source window:
{numbered_source}
'''

        model = os.getenv("LOK_IMPROVEMENT_MODEL", "openai/gpt-oss-20b")
        try:
            client = Groq(api_key=api_key, timeout=120.0, max_retries=2)
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "Return only a valid JSON patch. Never return markdown."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_completion_tokens=4096,
                reasoning_effort="low",
                response_format={"type": "json_object"}
            )
        except Exception as error:
            message = str(error)
            if "rate_limit" in message.lower() or "429" in message:
                raise RuntimeError("Groq رفض الطلب بسبب حد الاستخدام أو سرعة الطلبات. انتظر دقيقة ثم أعد المحاولة. التفاصيل: " + message) from error
            if "context" in message.lower() or "token" in message.lower():
                raise RuntimeError("حجم سياق الإصلاح تجاوز الحد المتاح لدى Groq. قلّص الجزء المتأثر أو أعد المحاولة. التفاصيل: " + message) from error
            raise RuntimeError("فشل الاتصال بخدمة Groq أثناء إنشاء الإصلاح: " + message) from error

        choice = response.choices[0] if response.choices else None
        if choice is None:
            raise RuntimeError("Groq لم يُرجع أي اختيار لإصلاح الملف.")
        if getattr(choice, "finish_reason", None) == "length":
            raise RuntimeError("انتهى حد طول رد Groq قبل اكتمال الإصلاح؛ لم يتم تغيير الملف.")
        content = getattr(choice.message, "content", None) or ""
        content = content.strip()
        if not content:
            raise RuntimeError("Groq أرسل ردًا فارغًا. لم يتم تغيير الملف.")
        if content.startswith("```"):
            content_lines = content.splitlines()
            if content_lines and content_lines[0].startswith("```"):
                content_lines = content_lines[1:]
            if content_lines and content_lines[-1].strip() == "```":
                content_lines = content_lines[:-1]
            content = "\n".join(content_lines).strip()
        first = content.find("{")
        last = content.rfind("}")
        if first < 0 or last <= first:
            raise RuntimeError("رد Groq لا يحتوي على JSON صالح للتعديل.")
        try:
            patch = json.loads(content[first:last + 1])
        except json.JSONDecodeError as error:
            raise RuntimeError("Groq أعاد بيانات تعديل غير مفهومة (JSON غير صالح).") from error

        start_line = patch.get("start_line")
        end_line = patch.get("end_line")
        replacement = patch.get("replacement")
        if (not isinstance(start_line, int) or isinstance(start_line, bool)
                or not isinstance(end_line, int) or isinstance(end_line, bool)):
            raise RuntimeError("بيانات الإصلاح لا تحتوي على أرقام أسطر صحيحة.")
        if not (window_start <= start_line <= issue_line <= end_line <= window_end):
            raise RuntimeError("رفضت حماية LOK التعديل لأن نطاقه خرج عن الجزء المسموح أو لم يشمل المشكلة.")
        if end_line - start_line > 80:
            raise RuntimeError("نطاق التعديل الذي اقترحه الذكاء الاصطناعي كبير أكثر من اللازم.")
        if not isinstance(replacement, list) or len(replacement) > 120:
            raise RuntimeError("رد الإصلاح لا يحتوي على قائمة أسطر بديلة صالحة.")
        if any(not isinstance(line, str) or "\n" in line or "\r" in line or len(line) > 20000 for line in replacement):
            raise RuntimeError("صيغة الأسطر البديلة غير صالحة أو طويلة بشكل غير آمن.")

        updated_lines = lines[:start_line - 1] + replacement + lines[end_line:]
        newline = "\r\n" if "\r\n" in original else "\n"
        updated = newline.join(updated_lines)
        if original.endswith(("\n", "\r")):
            updated += newline
        if not updated.strip() or updated == original:
            raise RuntimeError("لم ينتج Groq أي تغيير فعلي قابل للتطبيق.")
        if len(updated.encode("utf-8")) > self.max_file_size:
            raise RuntimeError("حجم الملف بعد الإصلاح تجاوز الحد المسموح.")
        try:
            ast.parse(updated, filename=str(target))
        except SyntaxError as error:
            raise RuntimeError(
                f"التعديل المقترح لم يجتز فحص Python عند السطر {error.lineno}: {error.msg}"
            ) from error
        risks = introduced_risks(original, updated)
        if risks:
            raise RuntimeError(
                "رفضت حماية LOK التعديل لأنه يضيف عمليات حساسة: " + "، ".join(risks)
                + ". اعمل التعديل يدويًا لو كنت متأكدًا منه."
            )
        return original, updated

    def _apply_accepted_suggestion(self, suggestion):
        target = self._safe_target(suggestion.get("file", ""))
        original, updated = self._make_ai_patch(target, suggestion)

        # لا نستبدل الملف إذا عدّله المستخدم أو برنامج آخر أثناء طلب Groq.
        current_source = target.read_text(encoding="utf-8-sig")
        original_digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
        current_digest = hashlib.sha256(current_source.encode("utf-8")).hexdigest()
        if current_digest != original_digest:
            raise RuntimeError("الملف اتغير أثناء تجهيز الإصلاح. أعد فحص الاقتراح قبل تطبيقه.")

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        relative_target = target.relative_to(self.project_dir)

        # نحفظ نسخة الاختبار قبل لمس الملف الأصلي.
        sandbox_file = self.sandbox_dir / stamp / relative_target
        sandbox_file.parent.mkdir(parents=True, exist_ok=True)
        with open(sandbox_file, "w", encoding="utf-8", newline="") as sandbox_stream:
            sandbox_stream.write(updated)
        ast.parse(sandbox_file.read_text(encoding="utf-8"), filename=str(sandbox_file))

        # النسخة الاحتياطية هي نقطة الرجوع إذا تعذر حفظ حالة الاقتراح لاحقًا.
        backup = self.backups_dir / stamp / relative_target
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, backup)

        temp_path = None
        try:
            fd, temp_name = tempfile.mkstemp(
                prefix=f".{target.stem}_", suffix=".tmp", dir=str(target.parent)
            )
            temp_path = Path(temp_name)
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as file:
                file.write(updated)
                file.flush()
                os.fsync(file.fileno())
            ast.parse(temp_path.read_text(encoding="utf-8"), filename=str(target))
            latest_source = target.read_text(encoding="utf-8-sig")
            latest_digest = hashlib.sha256(latest_source.encode("utf-8")).hexdigest()
            if latest_digest != original_digest:
                raise RuntimeError("تم تغيير الملف قبل لحظة الحفظ؛ ألغيت العملية لحماية تعديلاتك.")
            replace_error = None
            for attempt in range(5):
                try:
                    os.replace(temp_path, target)
                    temp_path = None
                    replace_error = None
                    break
                except PermissionError as error:
                    replace_error = error
                    if attempt < 4:
                        import time
                        time.sleep(0.25 * (attempt + 1))
            if replace_error is not None:
                raise replace_error
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

        try:
            diff_text = "".join(difflib.unified_diff(
                original.splitlines(keepends=True), updated.splitlines(keepends=True),
                fromfile=f"a/{relative_target.as_posix()}", tofile=f"b/{relative_target.as_posix()}"))
            (backup.parent / (backup.name + ".diff")).write_text(diff_text, encoding="utf-8")
        except OSError:
            pass  # الفرق للمراجعة فقط ولا يلغي إصلاحًا تم تطبيقه

        message = (
            "تم تطبيق الإصلاح واجتاز فحص صياغة Python. "
            f"النسخة الاحتياطية: {backup.relative_to(self.project_dir)}"
        )
        return message, backup, target

    def _restore_backup(self, target, backup):
        # Restore a backup atomically if saving the accepted state fails.
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{target.stem}_rollback_", suffix=".tmp", dir=str(target.parent)
        )
        os.close(fd)
        temp_path = Path(temp_name)
        try:
            shutil.copy2(backup, temp_path)
            replace_error = None
            for attempt in range(5):
                try:
                    os.replace(temp_path, target)
                    temp_path = None
                    replace_error = None
                    break
                except PermissionError as error:
                    replace_error = error
                    if attempt < 4:
                        import time
                        time.sleep(0.25 * (attempt + 1))
            if replace_error is not None:
                raise replace_error
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def update_suggestion_status(self, suggestion_id, new_status):
        if new_status not in {"accepted", "rejected"}:
            return False, "حالة الاقتراح غير مسموح بها."
        suggestions = self.get_suggestions()
        found = next(
            (item for item in suggestions
             if isinstance(item, dict) and item.get("id") == suggestion_id),
            None
        )
        if found is None:
            return False, "لم يتم العثور على هذا الاقتراح."
        if found.get("status") != "pending":
            return False, "تم اتخاذ قرار بشأن هذا الاقتراح من قبل."

        if new_status == "rejected":
            found["status"] = "rejected"
            found["decision_note"] = "تم رفض الاقتراح."
            found["decision_at"] = datetime.now().isoformat(timespec="seconds")
            self._save_json(self.suggestions_path, suggestions)
            try:
                self._record_history("suggestion_rejected", {
                    "id": suggestion_id, "file": found.get("file"), "title": found.get("title")
                })
            except Exception:
                pass
            return True, found["decision_note"]

        backup = None
        target = None
        try:
            apply_message, backup, target = self._apply_accepted_suggestion(found)
            found["status"] = "accepted"
            found["decision_note"] = apply_message
            found["decision_at"] = datetime.now().isoformat(timespec="seconds")
            try:
                self._save_json(self.suggestions_path, suggestions)
            except Exception as save_error:
                # لا نترك الملف متغيرًا بينما تظل حالة الاقتراح معلّقة.
                try:
                    self._restore_backup(target, backup)
                    found["status"] = "pending"
                    found["decision_note"] = None
                    found["decision_at"] = None
                    try:
                        self._save_json(self.suggestions_path, suggestions)
                    except Exception:
                        pass
                    raise RuntimeError(
                        "تعذر حفظ حالة الاقتراح؛ أعد LOK الملف الأصلي من النسخة الاحتياطية. "
                        "لم يتم اعتماد الاقتراح. السبب: " + str(save_error)
                    ) from save_error
                except Exception as rollback_error:
                    if isinstance(rollback_error, RuntimeError):
                        raise
                    raise RuntimeError(
                        "تعذر حفظ حالة الاقتراح وفشل التراجع التلقائي. "
                        f"النسخة الاحتياطية موجودة في: {backup}. السبب: {rollback_error}"
                    ) from rollback_error

            # فشل سجل التاريخ لا يلغي إصلاحًا تم تطبيقه وحفظ حالته بنجاح.
            history_warning = ""
            try:
                self._record_history("suggestion_accepted", {
                    "id": suggestion_id, "file": found.get("file"),
                    "title": found.get("title"), "decision_note": found.get("decision_note")
                })
            except Exception as history_error:
                history_warning = "\nتنبيه: تعذر تحديث سجل العمليات: " + str(history_error)
            return True, found["decision_note"] + history_warning

        except Exception as error:
            try:
                self._record_history("suggestion_apply_failed", {
                    "id": suggestion_id, "file": found.get("file"), "error": str(error)
                })
            except Exception:
                pass
            return False, "لم يتم اعتماد الاقتراح. السبب: " + str(error)

    # إنشاء نسخة اختبار منفصلة
    def create_sandbox(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        destination = self.sandbox_dir / timestamp
        destination.mkdir(parents=True, exist_ok=False)
        for path in self.discover_files():
            if self.stop_requested:
                break
            relative = path.relative_to(self.project_dir)
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(path, target)
            except OSError:
                continue
        self._record_history("sandbox_created", {"path": str(destination)})
        return destination

    # النسخ الاحتياطي
    def backup_file(self, relative_path):
        source = self._safe_target(relative_path)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        destination = self.backups_dir / timestamp / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        self._record_history("backup_created", {"file": relative_path})
        return destination

    # السجل والتقارير
    def get_history(self):
        history = self._load_json(self.history_path, [])
        return history if isinstance(history, list) else []

    def get_latest_reports(self, limit=10):
        files = sorted(self.reports_dir.glob("report_*.json"), reverse=True)
        return [self._load_json(path, {}) for path in files[:limit]]

    # تشغيل الفحص
    def run_scan(self):
        report = self.inspect_project()
        suggestions = self.generate_suggestions(report)
        report["suggestions_count"] = len(suggestions)
        report["pending_suggestions_count"] = sum(1 for item in suggestions if item.get("status") == "pending")
        return report

    def stop(self):
        self.stop_requested = True

    def run(self):
        self.stop_requested = False
        try:
            self.status_changed.emit("بدأ الفحص الذاتي.")
            report = self.run_scan()
            self.status_changed.emit("انتهى الفحص. عدد المشكلات: " + str(report["summary"]["total_issues"]))
            self.scan_completed.emit(report)
        except Exception as error:
            self.error_occurred.emit(str(error))
        finally:
            self.status_changed.emit("انتهى عمل محرك الفحص.")
