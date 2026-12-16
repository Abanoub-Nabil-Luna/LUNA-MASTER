"""Optional, permission-aware capability services for LOK.

The module is local-first. Optional integrations are detected at runtime and
remain disabled until the user enables/configures them. It never runs uploaded
code or arbitrary shell commands.
"""
from __future__ import annotations

import ast
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any
from loky_office_package import OfficePackageInspectionError, inspect_office_package
from modules.foundation.path_safety import has_reparse_component


FEATURES: dict[str, dict[str, str]] = {
    # Fiction-inspired unified assistant layer
    "adaptive_personas": {"label": "شخصيات وأساليب تفاعل قابلة للتبديل", "group": "الشخصية والتفاعل", "state": "ready"},
    "multi_perspective_reasoning": {"label": "مراجعة القرارات من زوايا متعددة", "group": "الذكاء والتحليل", "state": "ready"},
    "mission_briefings": {"label": "ملخص حالة ومهام على هيئة إحاطة", "group": "الذكاء والتحليل", "state": "ready"},
    "explainable_actions": {"label": "شرح سبب وخطوات الإجراءات", "group": "الأمان والتحكم", "state": "ready"},
    "proactive_context": {"label": "اقتراح المساعدة حسب سياق العمل", "group": "الاستقلالية والمبادرة", "state": "ready"},
    "visual_avatar": {"label": "شخصية مرئية متحركة داخل الواجهة", "group": "الشخصية والتفاعل", "state": "ready"},
    "spatial_hologram": {"label": "عرض هولوجرام أو واقع معزز", "group": "الشخصية والتفاعل", "state": "needs_setup"},
    "voice_interruption": {"label": "مقاطعة كلام LOKY عند بدء المستخدم الحديث أثناء الرد الصوتي", "group": "الصوت والتواصل", "state": "ready"},
    "decision_simulation": {"label": "مقارنة سيناريوهات ونتائج محتملة", "group": "الذكاء والتحليل", "state": "ready"},
    "device_health_briefing": {"label": "إحاطة بصحة الجهاز وأدائه", "group": "التحكم بالكمبيوتر", "state": "ready"},
    "personal_learning_paths": {"label": "خطط تعلم تتكيف مع التقدم", "group": "التعلم والتطوير", "state": "ready"},
    "privacy_modes": {"label": "أوضاع خصوصية واضحة وتحكم سريع", "group": "الأمان والتحكم", "state": "ready"},
    # Core intelligence and memory
    "long_term_memory": {"label": "الذاكرة طويلة المدى", "group": "الذكاء والذاكرة", "state": "ready"},
    "short_term_memory": {"label": "ذاكرة سياق المحادثة", "group": "الذكاء والذاكرة", "state": "ready"},
    "user_preferences": {"label": "ملف شخصية وتفضيلات المستخدم", "group": "الذكاء والذاكرة", "state": "ready"},
    "conversation_learning": {"label": "التعلم من المحادثات", "group": "الذكاء والذاكرة", "state": "ready"},
    "context_awareness": {"label": "السياق والنافذة النشطة", "group": "الذكاء والذاكرة", "state": "ready"},
    "multi_step_planning": {"label": "التخطيط متعدد الخطوات", "group": "الذكاء والذاكرة", "state": "ready"},
    "answer_review": {"label": "مراجعة الإجابات واكتشاف الأخطاء", "group": "الذكاء والذاكرة", "state": "ready"},
    # Voice
    "voice_input": {"label": "تحويل الكلام إلى نص", "group": "الصوت والتواصل", "state": "ready"},
    "voice_output": {"label": "تحويل النص إلى كلام", "group": "الصوت والتواصل", "state": "ready"},
    "wake_word_listener": {"label": "كلمة التنشيط لوك عبر التعرف الصوتي المحلي", "group": "الصوت والتواصل", "state": "ready"},
    "continuous_voice": {"label": "الاستماع الصوتي المستمر داخل الواجهة", "group": "الصوت والتواصل", "state": "ready"},
    "voice_personas": {"label": "الأصوات والشخصيات وسرعة الكلام", "group": "الصوت والتواصل", "state": "ready"},
    "speaker_recognition": {"label": "تمييز المتحدثين", "group": "الصوت والتواصل", "state": "ready"},
    "background_voice": {"label": "التحدث دون فتح الواجهة", "group": "الصوت والتواصل", "state": "ready"},
    # Computer
    "computer_control": {"label": "فتح البرامج والمواقع والمجلدات", "group": "التحكم بالكمبيوتر", "state": "ready"},
    "mouse_keyboard": {"label": "التحكم بالماوس والكيبورد", "group": "التحكم بالكمبيوتر", "state": "ready"},
    "screen_understanding": {"label": "التقاط الشاشة وقراءة النصوص", "group": "التحكم بالكمبيوتر", "state": "ready"},
    "window_management": {"label": "إدارة النوافذ", "group": "التحكم بالكمبيوتر", "state": "ready"},
    "workflow_automation": {"label": "تنفيذ سير عمل متعدد الخطوات", "group": "التحكم بالكمبيوتر", "state": "ready"},
    "system_monitor": {"label": "مراقبة موارد الجهاز", "group": "التحكم بالكمبيوتر", "state": "ready"},
    # Files
    "file_reading": {"label": "قراءة المستندات والملفات", "group": "الملفات والمحتوى", "state": "ready"},
    "ocr": {"label": "OCR للصور وملفات PDF الممسوحة", "group": "الملفات والمحتوى", "state": "ready"},
    "project_analysis": {"label": "تحليل المشروعات والأكواد", "group": "الملفات والمحتوى", "state": "ready"},
    "local_file_search": {"label": "البحث المحلي عن الملفات", "group": "الملفات والمحتوى", "state": "ready"},
    "file_creation": {"label": "إنشاء وتعديل الملفات", "group": "الملفات والمحتوى", "state": "ready"},
    "format_conversion": {"label": "تحويل صيغ الملفات", "group": "الملفات والمحتوى", "state": "ready"},
    "image_video_analysis": {"label": "تحليل الصور والفيديو", "group": "الملفات والمحتوى", "state": "ready"},
    # Proactive
    "reminders": {"label": "التذكيرات والتنبيهات", "group": "الاستقلالية والمبادرة", "state": "ready"},
    "task_planning": {"label": "إدارة المهام والمشروعات", "group": "الاستقلالية والمبادرة", "state": "ready"},
    "proactive_suggestions": {"label": "المساعدة الاستباقية", "group": "الاستقلالية والمبادرة", "state": "ready"},
    "background_jobs": {"label": "مهام الخلفية", "group": "الاستقلالية والمبادرة", "state": "ready"},
    "download_monitor": {"label": "متابعة التنزيلات وفحص ملفات التثبيت محليًا", "group": "الاستقلالية والمبادرة", "state": "ready"},
    # Safety
    "audit_log": {"label": "سجل العمليات", "group": "الحماية والأمان", "state": "ready"},
    "emergency_stop": {"label": "إيقاف الطوارئ", "group": "الحماية والأمان", "state": "ready"},
    "permission_gates": {"label": "صلاحيات وموافقات منفصلة", "group": "الحماية والأمان", "state": "ready"},
    "suspicious_process_detection": {"label": "مؤشرات العمليات المشبوهة", "group": "الحماية والأمان", "state": "ready"},
    "file_safety_scan": {"label": "فحص أولي للملفات", "group": "الحماية والأمان", "state": "ready"},
    # Development
    "vscode_integration": {"label": "مساعد VS Code", "group": "البرمجة والتطوير", "state": "ready"},
    "code_diagnostics": {"label": "فحص أخطاء Python", "group": "البرمجة والتطوير", "state": "ready"},
    "self_improvement": {"label": "اقتراحات التطوير الذاتي", "group": "البرمجة والتطوير", "state": "ready"},
    "sandbox_tests": {"label": "اختبار التعديلات ونسخ احتياطي", "group": "البرمجة والتطوير", "state": "ready"},
    "plugin_system": {"label": "نظام الإضافات والمهارات", "group": "البرمجة والتطوير", "state": "ready"},
    # Knowledge and offline
    "web_learning": {"label": "البحث والتعلم من الإنترنت", "group": "الإنترنت والمعرفة", "state": "ready"},
    "source_verification": {"label": "تسجيل المصادر ومراجعتها", "group": "الإنترنت والمعرفة", "state": "ready"},
    "local_knowledge_base": {"label": "قاعدة معرفة محلية", "group": "الإنترنت والمعرفة", "state": "ready"},
    "offline_tasks": {"label": "المهام المحلية دون إنترنت", "group": "الإنترنت والمعرفة", "state": "ready"},
    # Devices
    # Personalization and extras
    "media_control": {"label": "التحكم الأساسي بالوسائط", "group": "التخصيص والترفيه", "state": "ready"},
    "utilities": {"label": "الآلة الحاسبة والمؤقت", "group": "التخصيص والترفيه", "state": "ready"},
    "translation_writing": {"label": "الترجمة والكتابة والتلخيص", "group": "التخصيص والترفيه", "state": "ready"},
    "meeting_notes": {"label": "ملاحظات الاجتماعات بموافقة المشاركين", "group": "التخصيص والترفيه", "state": "ready"},
    "camera_recognition": {"label": "الكاميرا والتعرف على الأشياء", "group": "مستقبلية", "state": "needs_setup"},
    "usage_analytics": {"label": "إحصائيات استخدام الكمبيوتر", "group": "مستقبلية", "state": "ready"},
    "backup_restore": {"label": "النسخ الاحتياطي والاستعادة", "group": "مستقبلية", "state": "ready"},
    # Added capabilities stay inside the existing 11 core systems.
    "study_workspace": {"label": "مركز الدراسة: مصادر ومذكرات وبطاقات واختبارات وخطط", "group": "التعلم والدراسة", "state": "ready"},
    "lecture_transcription": {"label": "تفريغ الفيديوهات والمحاضرات إلى نص مع طوابع زمنية", "group": "التعلم والدراسة", "state": "ready"},
    "video_lecture_summary": {"label": "تلخيص الفيديوهات والمحاضرات وإنشاء مذكرة PDF", "group": "التعلم والدراسة", "state": "ready"},
    "source_based_exams": {"label": "إنشاء امتحانات من PDF والمستندات مع مفتاح إجابة", "group": "التعلم والدراسة", "state": "ready"},
    "quiz_auto_grading": {"label": "تصحيح اختبارات الاختيار من متعدد وإظهار التفسير", "group": "التعلم والدراسة", "state": "ready"},
    "pdf_authoring_images": {"label": "إنشاء مستندات PDF عربية وإدراج صور محلية", "group": "الملفات والمحتوى", "state": "ready"},
    "image_generation": {"label": "إنشاء صور عبر مزود صور خارجي بعد إعداد المفتاح", "group": "الوسائط والإبداع", "state": "ready"},
    "answer_quality_lab": {"label": "مدقق جودة الإجابات ومؤشرات الهلوسة", "group": "الجودة والموثوقية", "state": "ready"},
    "model_evaluation_lab": {"label": "مختبر قياس التفكير والبرمجة واللغة والسرعة", "group": "الجودة والموثوقية", "state": "ready"},
    "model_finetuning": {"label": "تهيئة Fine-Tuning وLoRA وQLoRA للنماذج المفتوحة", "group": "التعلم والتطوير", "state": "ready"},
    "hybrid_runtime": {"label": "توزيع واعٍ بالموارد بين المحلي والسحابي", "group": "التشغيل والأداء", "state": "ready"},
    "audio_denoising": {"label": "تقليل ضوضاء الصوت قبل التعرف على الكلام", "group": "الصوت والتواصل", "state": "ready"},
}

STATE_LABELS = {"ready": "متاحة", "partial": "متاحة جزئيًا", "needs_setup": "تحتاج إعدادًا"}


class CapabilityRegistry:
    """Persistent feature switches and truthful implementation status."""
    def __init__(self, project_dir: str | Path):
        self.project_dir = Path(project_dir).resolve()
        self.config_path = self.project_dir / "lok_config.json"
        self.data = self._read_config()
        feature_flags = self.data.setdefault("features", {})
        # Purge legacy phone-only switches so they cannot linger as active settings.
        for obsolete_key in ("phone_integration", "phone_notifications", "smart_devices", "device_sync"):
            feature_flags.pop(obsolete_key, None)
        for key in FEATURES:
            feature_flags.setdefault(key, FEATURES[key]["state"] == "ready")
        self._write_config()

    def _read_config(self) -> dict[str, Any]:
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def _write_config(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix="lok_config_", suffix=".tmp", dir=str(self.project_dir))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(self.data, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, self.config_path)
        finally:
            try: os.unlink(tmp)
            except OSError: pass

    def enabled(self, key: str) -> bool:
        return bool(self.data.get("features", {}).get(key, False))

    def set_enabled(self, key: str, enabled: bool) -> None:
        if key not in FEATURES:
            raise KeyError(key)
        self.data.setdefault("features", {})[key] = bool(enabled)
        self._write_config()

    def set_all_enabled(self, enabled: bool = True) -> int:
        """Toggle every in-scope feature; sensitive actions still use separate permission gates."""
        flags = self.data.setdefault("features", {})
        for key in FEATURES:
            flags[key] = bool(enabled)
        self._write_config()
        return len(FEATURES)

    def rows(self) -> list[dict[str, str | bool]]:
        return [{"key": key, **meta, "enabled": self.enabled(key),
                 "status": STATE_LABELS.get(meta["state"], "غير معروف")}
                for key, meta in FEATURES.items()]

    def summary(self) -> str:
        rows = self.rows()
        ready = sum(1 for row in rows if row["state"] == "ready")
        partial = sum(1 for row in rows if row["state"] == "partial")
        setup = sum(1 for row in rows if row["state"] == "needs_setup")
        return f"إجمالي المهارات: {len(rows)} | متاحة: {ready} | جزئية: {partial} | تحتاج إعدادًا: {setup}"


class DocumentReader:
    """Extract text from common office formats and images without executing them."""
    MAX_BYTES = 30 * 1024 * 1024
    MAX_CHARS = 120_000

    @classmethod
    def read(cls, file_path: str | Path, ocr_enabled: bool = True) -> str:
        path = Path(file_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"الملف غير موجود: {path}")
        if path.stat().st_size > cls.MAX_BYTES:
            raise ValueError("حجم الملف أكبر من الحد الآمن (30 ميجابايت).")
        ext = path.suffix.lower()
        if ext in {".docx", ".xlsx", ".xlsm", ".pptx"}:
            # Validate the ZIP/OOXML container before passing it to a format parser.
            # Read-only features (macros, signatures, review data) remain readable;
            # this preflight only rejects malformed or resource-exhausting packages.
            inspect_office_package(path)
        if ext in {".txt", ".md", ".py", ".js", ".json", ".html", ".css", ".xml", ".csv", ".log", ".ini", ".yaml", ".yml", ".sql", ".bat", ".cmd", ".java", ".cpp", ".c", ".h", ".cs", ".php", ".rb", ".go", ".rs", ".sh", ".toml"}:
            text = path.read_text(encoding="utf-8", errors="replace")
        elif ext == ".pdf":
            selected_backend = str(os.environ.get("VEIO_DOCUMENT_BACKEND", "pypdf") or "pypdf").strip().casefold()
            if selected_backend == "docling":
                # Docling is opt-in and requires pre-fetched local model artifacts.
                # The adapter refuses to run without offline flags; it never falls
                # back silently to a cloud service or downloads model weights.
                from luna_docling import DoclingPDFReader
                text = DoclingPDFReader.read_pdf(path, max_chars=cls.MAX_CHARS)
            elif selected_backend in {"pypdf", "lightweight", ""}:
                try:
                    text = cls._read_pdf(path)
                except ImportError:
                    if not ocr_enabled:
                        raise
                    text = cls._ocr_pdf(path)
                except ValueError as exc:
                    raise ValueError(f"الملف PDF تالفًا أو محميًا ولا يمكن قراءته: {exc}") from exc
            else:
                raise ValueError("محرك قراءة PDF غير معروف. استخدم pypdf أو docling.")
            if not text.strip() and ocr_enabled:
                text = cls._ocr_pdf(path)
        elif ext == ".docx":
            from docx import Document
            doc = Document(str(path))
            chunks = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    chunks.append(" | ".join(cell.text for cell in row.cells))
            text = "\n".join(chunks)
        elif ext in {".xlsx", ".xlsm"}:
            from openpyxl import load_workbook
            workbook = load_workbook(str(path), read_only=True, data_only=True)
            chunks = []
            try:
                for sheet in workbook.worksheets:
                    chunks.append(f"[ورقة: {sheet.title}]")
                    for row in sheet.iter_rows(values_only=True):
                        values = [str(v) for v in row if v is not None]
                        if values: chunks.append("\t".join(values))
            finally:
                workbook.close()
            text = "\n".join(chunks)
        elif ext == ".xls":
            import xlrd
            book = xlrd.open_workbook(str(path), on_demand=True)
            chunks = []
            for sheet in book.sheets():
                chunks.append(f"[ورقة: {sheet.name}]")
                for row in range(sheet.nrows):
                    values = [str(v) for v in sheet.row_values(row) if str(v).strip()]
                    if values: chunks.append("\t".join(values))
            text = "\n".join(chunks)
        elif ext == ".pptx":
            from pptx import Presentation
            prs = Presentation(str(path))
            chunks = []
            for index, slide in enumerate(prs.slides, 1):
                chunks.append(f"[الشريحة {index}]")
                for shape in slide.shapes:
                    if getattr(shape, "has_text_frame", False) and shape.text.strip():
                        chunks.append(shape.text)
                    if getattr(shape, "has_table", False):
                        for row in shape.table.rows:
                            chunks.append(" | ".join(cell.text for cell in row.cells))
            text = "\n".join(chunks)
        elif ext in {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}:
            if not ocr_enabled:
                raise RuntimeError("ميزة OCR معطلة من مركز المهارات.")
            text = cls._ocr_image(path)
        else:
            text = cls._read_with_markitdown(path, ext)
        text = str(text or "").strip()
        if not text and ext == ".pdf":
            return "لم أتمكن من استخراج نص من PDF. قد يكون ممسوحًا ضوئيًا؛ ثبّت Tesseract وpypdfium2 لتفعيل OCR."
        if not text:
            return "لم يتم العثور على نص قابل للاستخراج داخل الملف."
        return text[:cls.MAX_CHARS]

    MARKITDOWN_EXTENSIONS = frozenset({
        ".odt", ".odp", ".ods", ".rtf", ".epub", ".eml", ".msg", ".ipynb",
    })

    @classmethod
    def _read_with_markitdown(cls, path: Path, ext: str) -> str:
        """Use the optional local MarkItDown converter for an explicit format allowlist.

        Plugins and hosted AI clients are disabled. Only the already-resolved local
        file path is passed to the converter; URL inputs, archives and arbitrary
        extensions are not accepted through this fallback.
        """
        if ext not in cls.MARKITDOWN_EXTENSIONS:
            raise ValueError(f"نوع الملف {ext or 'غير معروف'} غير مدعوم لاستخراج النص.")
        try:
            from markitdown import MarkItDown
        except ImportError as exc:
            raise RuntimeError(
                "قراءة هذا النوع تحتاج MarkItDown الاختياري. ثبّت المتطلبات من requirements-optional.txt."
            ) from exc
        try:
            converter = MarkItDown(enable_plugins=False)
            result = converter.convert(str(path))
            content = getattr(result, "text_content", "")
            if not isinstance(content, str) or not content.strip():
                raise RuntimeError("لم يُرجع MarkItDown نصًا قابلًا للاستخدام.")
            return content[:cls.MAX_CHARS]
        except Exception as exc:
            if isinstance(exc, RuntimeError):
                raise
            raise RuntimeError(
                f"تعذر استخراج النص بواسطة MarkItDown ({type(exc).__name__})."
            ) from None

    @staticmethod
    def _read_pdf(path: Path) -> str:
        from pypdf import PdfReader
        reader = PdfReader(str(path), strict=False)
        chunks = []
        for page_number, page in enumerate(reader.pages, 1):
            page_text = str(page.extract_text() or "").strip()
            if page_text:
                chunks.append(f"[صفحة {page_number}]\n{page_text}")
        return "\n\n".join(chunks)

    @staticmethod
    def _configure_tesseract(pytesseract) -> None:
        executable = shutil.which("tesseract")
        if not executable and os.name == "nt":
            candidates = [
                Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR" / "tesseract.exe",
                Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Tesseract-OCR" / "tesseract.exe",
            ]
            executable = next((str(path) for path in candidates if path.is_file()), None)
        if executable:
            pytesseract.pytesseract.tesseract_cmd = executable
        else:
            raise RuntimeError("لم يتم العثور على Tesseract OCR. ثبّت البرنامج وأضفه إلى PATH.")

    @staticmethod
    def _ocr_image(path: Path) -> str:
        from PIL import Image
        import pytesseract
        DocumentReader._configure_tesseract(pytesseract)
        with Image.open(path) as image:
            return pytesseract.image_to_string(image, lang="ara+eng")

    @staticmethod
    def _ocr_pdf(path: Path) -> str:
        import pypdfium2 as pdfium
        import pytesseract
        DocumentReader._configure_tesseract(pytesseract)
        pdf = pdfium.PdfDocument(str(path))
        chunks = []
        page_count = len(pdf)
        try:
            for index in range(min(page_count, 40)):
                page = pdf[index]
                bitmap = page.render(scale=1.6)
                image = bitmap.to_pil()
                try:
                    extracted = pytesseract.image_to_string(image, lang="ara+eng")
                finally:
                    try:
                        image.close()
                    except Exception:
                        pass
                    try:
                        bitmap.close()
                    except Exception:
                        pass
                    try:
                        page.close()
                    except Exception:
                        pass
                chunks.append(f"[صفحة {index + 1}]\n{extracted.strip()}")
        finally:
            pdf.close()
        if page_count > 40:
            chunks.append(f"[ملاحظة] تمت قراءة أول 40 صفحة من أصل {page_count} صفحة في هذه العملية لتقليل استهلاك الذاكرة.")
        return "\n\n".join(chunks)


class BackupManager:
    """Create and restore explicit project archives; never includes credentials."""
    EXCLUDED_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache"}
    EXCLUDED_NAMES = {".env", ".env.local", ".env.development", ".env.production", "audit_log.jsonl", "credentials.json", "token.json"}

    def __init__(self, project_dir: str | Path):
        self.project_dir = Path(project_dir).resolve()
        self.backup_dir = self.project_dir / "backups"

    def create_backup(self, label: str = "manual") -> Path:
        if has_reparse_component(self.backup_dir):
            raise OSError("Refusing redirected backup directory (symlink or reparse point).")
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_label = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(label))[:30] or "manual"
        target = self.backup_dir / f"LOK_backup_{stamp}_{safe_label}.zip"
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for current, dirs, files in os.walk(self.project_dir):
                dirs[:] = [d for d in dirs if d not in self.EXCLUDED_DIRS and d != "backups"]
                for name in files:
                    if (name in self.EXCLUDED_NAMES or name.startswith(".env.")
                            or name.endswith((".pyc", ".tmp", ".pem", ".key"))):
                        continue
                    path = Path(current) / name
                    try:
                        archive.write(path, path.relative_to(self.project_dir))
                    except OSError:
                        continue
        return target

    def create_daily_backup(self, retention_days: int = 10) -> Path:
        """نسخة يومية واحدة (بدون .env/مفاتيح)، وتمسح اليومية الأقدم من retention_days؛ النسخ اليدوية ما بتتلمسش."""
        if has_reparse_component(self.backup_dir):
            raise OSError("Refusing redirected backup directory (symlink or reparse point).")
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now().strftime("%Y%m%d")
        existing = sorted(self.backup_dir.glob(f"LOK_backup_{today}_*_daily.zip"))
        if existing:
            target = existing[-1]
        else:
            target = self.create_backup("daily")
        keep = max(1, int(retention_days))
        daily = sorted(self.backup_dir.glob("LOK_backup_*_daily.zip"))
        for old in daily[:-keep]:
            try:
                old.unlink()
            except OSError:
                pass
        return target

    def restore_backup(self, archive_path: str | Path, confirm: bool = False) -> str:
        if not confirm:
            raise PermissionError("الاستعادة تستبدل ملفات المشروع؛ يلزم تأكيد صريح.")
        if has_reparse_component(Path(archive_path)):
            raise OSError("Refusing redirected backup archive (symlink or reparse point).")
        archive = Path(archive_path).resolve()
        with zipfile.ZipFile(archive, "r") as zf:
            for member in zf.infolist():
                target = (self.project_dir / member.filename).resolve()
                if self.project_dir not in target.parents and target != self.project_dir:
                    raise ValueError("الأرشيف يحتوي على مسار غير آمن.")
            zf.extractall(self.project_dir)
        return f"تمت استعادة النسخة من {archive.name}."


class PluginRegistry:
    """Simple local skill registry; plugins are metadata, never auto-executed."""
    def __init__(self, project_dir: str | Path):
        self.path = Path(project_dir) / "plugins.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.plugins = data if isinstance(data, list) else []
        except (OSError, ValueError, TypeError):
            self.plugins = []

    def list_plugins(self) -> list[dict[str, Any]]:
        return list(self.plugins)

    def register(self, name: str, description: str, entrypoint: str = "") -> dict[str, Any]:
        name = str(name or "").strip()[:100]
        if not name: raise ValueError("اسم الإضافة مطلوب.")
        if any(x.get("name", "").casefold() == name.casefold() for x in self.plugins):
            raise ValueError("الإضافة مسجلة بالفعل.")
        item = {"name": name, "description": str(description or "")[:500],
                "entrypoint": str(entrypoint or "")[:300], "enabled": False,
                "trusted": False, "created_at": datetime.now().astimezone().isoformat()}
        self.plugins.append(item)
        self._save()
        return item

    def _save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.plugins, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)


class LocalKnowledgeBase:
    """Offline, user-approved file index backed by SQLite FTS5 when available.

    The old JSON index is kept as a migration source; it is never deleted. FTS
    query syntax is built only from quoted tokens so user input cannot inject
    operators or alter the SQL statement.
    """
    SUPPORTED = {".txt", ".md", ".py", ".json", ".csv", ".log", ".yaml", ".yml"}
    IGNORED_DIRS = {
        ".git", ".venv", "venv", "node_modules", "__pycache__", "backups",
        "build", "dist", "generated_media", ".loky_backups", "state",
        "lok_data", "study_data", "self_improvement_data", "logs", "agent_logs",
        "automations",
    }
    SENSITIVE_NAMES = {
        ".env", ".env.local", ".env.production", "id_rsa", "id_ed25519",
        "credentials.json", "secrets.json", "token.json", "knowledge_index.json",
        "memory.json", "chat_history.json", "user_profile.json",
        "provider_selection.json", "reminders.json", "integrations.json",
        "subagent_tasks.json", "tasks.json", "google_calendar_token.json",
    }
    MAX_FILE_BYTES = 2 * 1024 * 1024
    MAX_TEXT_CHARS = 50_000
    MAX_FILES = 1_000
    MAX_QUERY_CHARS = 500

    def __init__(self, project_dir: str | Path):
        self.project_dir = Path(project_dir).expanduser().resolve()
        self.index_path = self.project_dir / "knowledge_index.sqlite3"
        self.legacy_index_path = self.project_dir / "knowledge_index.json"
        # A failed SQLite initialization (corrupt or locked database) must never
        # prevent VEIO from starting: the index degrades to "unavailable" and
        # both indexing and search report clearly. A pre-planted symbolic link
        # is a deliberate security refusal and keeps raising OSError.
        self._db_ready = False
        try:
            self._fts_available = self._ensure_schema()
        except sqlite3.Error:
            self._fts_available = False
        else:
            self._db_ready = True
            try:
                self._migrate_legacy_if_empty()
            except sqlite3.Error:
                pass

    def _connect(self) -> sqlite3.Connection:
        # SQLite may create adjacent WAL/SHM/journal files. Refuse pre-planted
        # symlinks before opening the database so indexing cannot write outside
        # the selected VEIO data directory.
        sidecars = (
            self.index_path,
            Path(str(self.index_path) + "-wal"),
            Path(str(self.index_path) + "-shm"),
            Path(str(self.index_path) + "-journal"),
        )
        if any(candidate.is_symlink() for candidate in sidecars):
            raise OSError("Refusing a symbolic link in the local knowledge database.")
        connection = sqlite3.connect(str(self.index_path), timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    def _ensure_schema(self) -> bool:
        self.project_dir.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        fts_available = True
        try:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS knowledge_documents (
                    id INTEGER PRIMARY KEY,
                    path TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    text TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL DEFAULT 0,
                    modified_ns INTEGER NOT NULL DEFAULT 0,
                    indexed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            try:
                connection.execute(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts
                    USING fts5(path UNINDEXED, name, text,
                               tokenize='unicode61 remove_diacritics 2')
                    """
                )
            except sqlite3.OperationalError:
                # Some SQLite builds omit FTS5. The same SQLite document store
                # remains usable with a bounded keyword-scoring fallback.
                fts_available = False
            connection.commit()
        finally:
            connection.close()
        return fts_available

    def _migrate_legacy_if_empty(self) -> None:
        if self.legacy_index_path.is_symlink() or not self.legacy_index_path.is_file():
            return
        connection = self._connect()
        try:
            count = int(connection.execute(
                "SELECT COUNT(*) FROM knowledge_documents"
            ).fetchone()[0])
        finally:
            connection.close()
        if count:
            return
        try:
            legacy = json.loads(self.legacy_index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            return
        if not isinstance(legacy, list):
            return
        rows = []
        for item in legacy[:self.MAX_FILES]:
            if not isinstance(item, dict):
                continue
            path = str(item.get("path") or "").strip()
            if not path:
                continue
            try:
                legacy_path = Path(path).expanduser()
                # Do not migrate records that now point at secret/credential files
                # or symbolic links. Keep the old JSON untouched for recovery.
                if legacy_path.is_symlink() or self._is_sensitive_file(legacy_path):
                    continue
                normalized_path = str(legacy_path.resolve(strict=False))
            except (OSError, RuntimeError, ValueError):
                continue
            name = str(item.get("name") or legacy_path.name)[:255]
            if self._is_sensitive_file(Path(name)):
                continue
            text = str(item.get("text") or "")[:self.MAX_TEXT_CHARS]
            if text:
                rows.append({
                    "path": normalized_path, "name": name, "text": text,
                    "size_bytes": 0, "modified_ns": 0,
                })
        if rows:
            self._replace_index(rows)

    @staticmethod
    def _is_sensitive_file(path: Path) -> bool:
        name = path.name.casefold()
        if name in LocalKnowledgeBase.SENSITIVE_NAMES:
            return True
        return (
            name.startswith(".env.")
            or "secret" in name
            or "credential" in name
            or name.endswith((".pem", ".key", ".p12", ".pfx"))
        )

    def _replace_index(self, records: list[dict[str, Any]]) -> None:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("DELETE FROM knowledge_documents")
            connection.executemany(
                """
                INSERT INTO knowledge_documents
                    (path, name, text, size_bytes, modified_ns)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        row["path"], row["name"], row["text"],
                        int(row.get("size_bytes", 0)),
                        int(row.get("modified_ns", 0)),
                    )
                    for row in records
                ],
            )
            if self._fts_available:
                try:
                    connection.execute("DELETE FROM knowledge_fts")
                    connection.execute(
                        """
                        INSERT INTO knowledge_fts(rowid, path, name, text)
                        SELECT id, path, name, text FROM knowledge_documents
                        """
                    )
                except sqlite3.OperationalError:
                    # Preserve the committed document store even on SQLite
                    # builds whose FTS5 tokenizer/runtime is unavailable.
                    self._fts_available = False
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def index_folder(self, folder: str | Path, max_files: int = 500) -> dict[str, int]:
        if not self._db_ready:
            raise OSError("فهرس المعرفة المحلي غير متاح؛ تعذر تهيئة قاعدة البيانات المحلية.")
        root = Path(folder).expanduser().resolve()
        if not root.is_dir():
            raise NotADirectoryError(str(root))
        try:
            file_limit = max(1, min(int(max_files), self.MAX_FILES))
        except (TypeError, ValueError, OverflowError):
            raise ValueError("حد الملفات غير صالح.") from None

        records: list[dict[str, Any]] = []
        ignored_names = self.IGNORED_DIRS
        for current, dirs, files in os.walk(root, followlinks=False):
            current_path = Path(current)
            dirs[:] = [
                name for name in dirs
                if name.casefold() not in ignored_names
                and not has_reparse_component(current_path / name)
            ]
            for name in sorted(files, key=str.casefold):
                path = current_path / name
                if path.suffix.casefold() not in self.SUPPORTED:
                    continue
                if has_reparse_component(path) or self._is_sensitive_file(path):
                    continue
                try:
                    stat = path.stat()
                    if not path.is_file() or stat.st_size > self.MAX_FILE_BYTES:
                        continue
                    body = path.read_text(encoding="utf-8", errors="replace")[:self.MAX_TEXT_CHARS]
                except (OSError, UnicodeError):
                    continue
                if not body.strip():
                    continue
                records.append({
                    "path": str(path.resolve()),
                    "name": name[:255],
                    "text": body,
                    "size_bytes": int(stat.st_size),
                    "modified_ns": int(stat.st_mtime_ns),
                })
                if len(records) >= file_limit:
                    break
            if len(records) >= file_limit:
                break

        # A single transaction replaces the index; interruption cannot leave a
        # half-written JSON-style snapshot visible to searches.
        self._replace_index(records)
        return {
            "files": len(records),
            "characters": sum(len(row["text"]) for row in records),
        }

    @staticmethod
    def _query_terms(query: str) -> list[str]:
        raw = str(query or "")[:LocalKnowledgeBase.MAX_QUERY_CHARS]
        terms = re.findall(r"[\w]+", raw, flags=re.UNICODE)
        unique = []
        seen = set()
        for term in terms:
            token = term.casefold()
            if len(token) > 1 and token not in seen:
                seen.add(token)
                unique.append(term)
            if len(unique) >= 20:
                break
        return unique

    @staticmethod
    def _excerpt(text: str, terms: list[str]) -> str:
        folded = text.casefold()
        positions = [folded.find(term.casefold()) for term in terms]
        positions = [position for position in positions if position >= 0]
        position = min(positions) if positions else 0
        return text[max(0, position - 180):position + 600]

    def search(self, query: str, limit: int = 10) -> list[dict[str, str]]:
        terms = self._query_terms(query)
        if not terms or not self._db_ready:
            return []
        try:
            result_limit = max(1, min(int(limit), 50))
        except (TypeError, ValueError, OverflowError):
            result_limit = 10

        connection = self._connect()
        try:
            rows = []
            if self._fts_available:
                # Each token is quoted as a standalone phrase. User-supplied
                # quotes, brackets, operators and column filters never reach
                # the FTS parser.
                match_expression = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
                try:
                    rows = connection.execute(
                        """
                        SELECT path, name, text, bm25(knowledge_fts) AS score
                        FROM knowledge_fts
                        WHERE knowledge_fts MATCH ?
                        ORDER BY score
                        LIMIT ?
                        """,
                        (match_expression, result_limit),
                    ).fetchall()
                except sqlite3.OperationalError:
                    rows = []
            if not rows:
                documents = connection.execute(
                    "SELECT path, name, text FROM knowledge_documents"
                ).fetchall()
                boundary_patterns = [
                    re.compile(r"(?<!\w)" + re.escape(term.casefold()) + r"(?!\w)", re.UNICODE)
                    for term in terms
                ]
                scored = []
                for item in documents:
                    haystack = (str(item["name"]) + " " + str(item["text"])).casefold()
                    score = sum(len(pattern.findall(haystack)) for pattern in boundary_patterns)
                    if score:
                        scored.append((score, item))
                scored.sort(key=lambda item: item[0], reverse=True)
                rows = [item for _, item in scored[:result_limit]]

            return [
                {
                    "path": str(row["path"]),
                    "name": str(row["name"]),
                    "excerpt": self._excerpt(str(row["text"]), terms),
                }
                for row in rows[:result_limit]
            ]
        except sqlite3.Error:
            return []
        finally:
            connection.close()


class VSCodeTools:
    """Safe VS Code launcher and static Python diagnostics."""
    @staticmethod
    def open_workspace(path: str | Path) -> tuple[bool, str]:
        folder = Path(path).expanduser().resolve()
        if not folder.is_dir(): return False, "مجلد المشروع غير موجود."
        executable = shutil.which("code")
        if not executable: return False, "أمر code غير موجود. ثبّت VS Code وأضفه إلى PATH."
        try:
            subprocess.Popen([executable, str(folder)], shell=False, close_fds=True)
            return True, "تم فتح المشروع في VS Code."
        except OSError as exc:
            return False, f"تعذر فتح VS Code: {exc}"

    @staticmethod
    def check_python(path: str | Path) -> list[str]:
        file = Path(path).expanduser().resolve()
        if not file.is_file() or file.suffix.lower() != ".py":
            raise ValueError("حدد ملف Python موجودًا.")
        try:
            ast.parse(file.read_text(encoding="utf-8", errors="replace"), filename=str(file))
        except SyntaxError as exc:
            return [f"SyntaxError في السطر {exc.lineno}: {exc.msg}"]
        # Add real static lint diagnostics when Ruff is installed; never execute the file.
        executable = shutil.which("ruff")
        if not executable:
            return []
        try:
            result = subprocess.run(
                [executable, "check", "--output-format", "concise", str(file)],
                capture_output=True, text=True, timeout=20, check=False, shell=False
            )
            if result.returncode == 0:      # clean file: Ruff's "All checks passed!" is not a diagnostic
                return []
            output = (result.stdout or result.stderr or "").strip()
            return [line[:500] for line in output.splitlines()[:80] if line.strip()]
        except Exception as exc:
            return [f"تعذر تشغيل Ruff: {exc}"]


class MediaController:
    """Best-effort media keys using optional pyautogui; no arbitrary scripts."""
    KEYS = {"play_pause": "playpause", "next": "nexttrack", "previous": "prevtrack", "stop": "stop"}

    @classmethod
    def send_key(cls, action: str) -> tuple[bool, str]:
        key = cls.KEYS.get(action)
        if not key: return False, "أمر الوسائط غير معروف."
        try:
            import pyautogui
            pyautogui.press(key)
            return True, "تم إرسال أمر الوسائط."
        except ImportError:
            return False, "ميزة الوسائط تحتاج تثبيت pyautogui."
        except Exception as exc:
            return False, f"تعذر التحكم بالوسائط: {exc}"


class ScreenReader:
    """One-shot, user-invoked screen OCR. No background screenshots."""
    @staticmethod
    def capture_text() -> str:
        import mss
        import pytesseract
        from PIL import Image
        DocumentReader._configure_tesseract(pytesseract)
        with mss.mss() as capture:
            monitor = capture.monitors[1]
            shot = capture.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.rgb)
        return pytesseract.image_to_string(image, lang="ara+eng")[:30_000]


class FormatConverter:
    """Local conversion with an allowlist and collision-safe publishing.

    Lightweight VEIO-native path first (existing required deps only: docx,
    openpyxl, pypdf, Pillow, reportlab), LibreOffice fallback for the rest.
    """

    FORMATS = {
        "pdf": "pdf",
        "docx": "docx",
        "odt": "odt",
        "rtf": "rtf",
        "txt": "txt:Text",
        "html": "html:XHTML Writer File",
        "xlsx": "xlsx",
        "ods": "ods",
        "csv": "csv:Text - txt - csv (StarCalc)",
        "pptx": "pptx",
        "odp": "odp",
    }

    NATIVE_MAX_INPUT_BYTES = 8 * 1024 * 1024
    NATIVE_MAX_TEXT_CHARS = 1_000_000
    NATIVE_MAX_TABLE_ROWS = 10_000
    NATIVE_MAX_TABLE_COLS = 100
    NATIVE_MAX_PDF_PAGES = 200
    NATIVE_IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".bmp")
    NATIVE_TEXT_SUFFIXES = (".txt", ".md")

    class NativeUnavailable(Exception):
        """The lightweight path cannot serve this pair; caller falls back."""

    @classmethod
    def supported_formats(cls) -> tuple[str, ...]:
        return tuple(cls.FORMATS)

    @classmethod
    def _is_native_pair(cls, path: Path, target_format: str) -> bool:
        suffix = path.suffix.lower()
        if target_format == "pdf" and suffix in cls.NATIVE_IMAGE_SUFFIXES:
            return True
        if target_format == "pdf" and suffix in cls.NATIVE_TEXT_SUFFIXES:
            return True
        if target_format == "docx" and suffix in cls.NATIVE_TEXT_SUFFIXES:
            return True
        if target_format == "txt" and suffix in (".docx", ".pdf", ".html", ".htm"):
            return True
        if target_format == "xlsx" and suffix == ".csv":
            return True
        if target_format == "csv" and suffix == ".xlsx":
            return True
        return False

    @classmethod
    def _native_input(cls, path: Path, target_format: str) -> Path:
        try:
            if path.stat().st_size > cls.NATIVE_MAX_INPUT_BYTES:
                raise ValueError(
                    f"حجم الملف أكبر من حد المسار الخفيف "
                    f"({cls.NATIVE_MAX_INPUT_BYTES // (1024 * 1024)} ميجابايت)."
                )
        except OSError as exc:
            raise cls.NativeUnavailable(str(exc)) from None
        return path

    @staticmethod
    def _read_text_capped(path: Path) -> str:
        text = path.read_text(encoding="utf-8", errors="replace")
        return text[:FormatConverter.NATIVE_MAX_TEXT_CHARS]

    @staticmethod
    def _markdown_to_docx_paragraphs(doc: Any, text: str) -> None:
        for raw_line in text.splitlines():
            line = raw_line.rstrip()
            if not line.strip():
                continue
            heading = re.match(r"^(#{1,6})\s+(.*)$", line)
            if heading:
                doc.add_heading(heading.group(2).strip(), level=min(len(heading.group(1)), 4))
            elif re.match(r"^[-•*]\s+", line.strip()):
                doc.add_paragraph(re.sub(r"^[-•*]\s+", "", line.strip()), style="List Bullet")
            else:
                doc.add_paragraph(line)

    @classmethod
    def _convert_native(cls, path: Path, target_format: str, output: Path) -> None:
        suffix = path.suffix.lower()
        try:
            if target_format == "pdf" and suffix in cls.NATIVE_IMAGE_SUFFIXES:
                from PIL import Image
                with Image.open(path) as image:
                    converted = image.convert("RGB") if image.mode not in ("RGB", "L") else image
                    converted.save(output, "PDF", resolution=150.0)
            elif target_format == "docx" and suffix in cls.NATIVE_TEXT_SUFFIXES:
                import docx
                document = docx.Document()
                cls._markdown_to_docx_paragraphs(document, cls._read_text_capped(path))
                document.save(output)
            elif target_format == "txt" and suffix == ".docx":
                import docx
                document = docx.Document(str(path))
                parts = [p.text for p in document.paragraphs if p.text.strip()]
                parts += [
                    cell.text for table in document.tables for row in table.rows for cell in row.cells
                    if cell.text.strip()
                ]
                output.write_text("\n".join(parts)[: cls.NATIVE_MAX_TEXT_CHARS], encoding="utf-8")
            elif target_format == "txt" and suffix in (".html", ".htm"):
                from html.parser import HTMLParser

                class _TextExtractor(HTMLParser):
                    SKIP = {"script", "style"}
                    def __init__(self) -> None:
                        super().__init__(convert_charrefs=True)
                        self.parts: list[str] = []
                        self._skip_depth = 0
                    def handle_starttag(self, tag, attrs):
                        if tag in self.SKIP:
                            self._skip_depth += 1
                    def handle_endtag(self, tag):
                        if tag in self.SKIP and self._skip_depth:
                            self._skip_depth -= 1
                    def handle_data(self, data):
                        if not self._skip_depth and data.strip():
                            self.parts.append(data.strip())

                parser = _TextExtractor()
                parser.feed(cls._read_text_capped(path))
                output.write_text("\n".join(parser.parts)[: cls.NATIVE_MAX_TEXT_CHARS], encoding="utf-8")
            elif target_format == "txt" and suffix == ".pdf":
                from pypdf import PdfReader
                reader = PdfReader(str(path))
                parts = []
                for page in reader.pages[: cls.NATIVE_MAX_PDF_PAGES]:
                    parts.append(page.extract_text() or "")
                output.write_text("\n".join(parts)[: cls.NATIVE_MAX_TEXT_CHARS], encoding="utf-8")
            elif target_format == "xlsx" and suffix == ".csv":
                import csv as csv_module
                from openpyxl import Workbook
                with path.open(encoding="utf-8-sig", errors="replace", newline="") as stream:
                    rows = list(csv_module.reader(stream))
                if len(rows) > cls.NATIVE_MAX_TABLE_ROWS:
                    raise ValueError(f"عدد الصفوف أكبر من {cls.NATIVE_MAX_TABLE_ROWS}.")
                workbook = Workbook()
                sheet = workbook.active
                for row in rows[: cls.NATIVE_MAX_TABLE_ROWS]:
                    sheet.append([cell[:1000] for cell in row[: cls.NATIVE_MAX_TABLE_COLS]])
                workbook.save(output)
            elif target_format == "csv" and suffix == ".xlsx":
                import csv as csv_module
                from openpyxl import load_workbook
                workbook = load_workbook(str(path), read_only=True, data_only=True)
                sheet = workbook.active
                with output.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv_module.writer(stream)
                    for index, row in enumerate(sheet.iter_rows(values_only=True)):
                        if index >= cls.NATIVE_MAX_TABLE_ROWS:
                            break
                        writer.writerow(["" if cell is None else str(cell)[:1000] for cell in row[: cls.NATIVE_MAX_TABLE_COLS]])
                workbook.close()
            elif target_format == "pdf" and suffix in cls.NATIVE_TEXT_SUFFIXES:
                from loky_media_study_tools import _font_pairs, _parse_blocks, _shape_arabic
                from reportlab.lib.enums import TA_RIGHT
                from reportlab.lib.pagesizes import A4
                from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
                from reportlab.lib.units import mm
                from reportlab.pdfbase import pdfmetrics
                from reportlab.pdfbase.ttfonts import TTFont
                from reportlab.platypus import (HRFlowable, Paragraph,
                                                SimpleDocTemplate, Spacer)

                font_name = bold_name = "Helvetica"
                for regular, bold in _font_pairs(path.parent):
                    try:
                        pdfmetrics.registerFont(TTFont("VEIOConvert", str(regular)))
                        font_name = bold_name = "VEIOConvert"
                        if bold:
                            try:
                                pdfmetrics.registerFont(TTFont("VEIOConvertBold", str(bold)))
                                bold_name = "VEIOConvertBold"
                            except Exception:
                                pass
                        break
                    except Exception:
                        continue

                styles = getSampleStyleSheet()
                body = ParagraphStyle("VEIOCvtBody", parent=styles["BodyText"],
                                      fontName=font_name, fontSize=10.5, leading=17,
                                      alignment=TA_RIGHT, spaceAfter=5)
                heading = ParagraphStyle("VEIOCvtHead", parent=styles["Heading2"],
                                         fontName=bold_name, fontSize=14, leading=21,
                                         alignment=TA_RIGHT, spaceBefore=10, spaceAfter=6)
                import html as html_module
                story: list[Any] = []
                for kind, content in _parse_blocks(cls._read_text_capped(path)):
                    if kind == "space":
                        story.append(Spacer(1, 6))
                    elif kind == "hr":
                        story.append(HRFlowable(width="100%", thickness=0.5))
                    elif kind.startswith("h"):
                        story.append(Paragraph(html_module.escape(_shape_arabic(str(content))), heading))
                    elif kind == "code":
                        story.append(Paragraph(html_module.escape(str(content)), body))
                    elif kind == "table":
                        for row in content[: cls.NATIVE_MAX_TABLE_ROWS]:
                            story.append(Paragraph(
                                html_module.escape(_shape_arabic(" | ".join(str(c) for c in row))),
                                body))
                    else:
                        story.append(Paragraph(html_module.escape(_shape_arabic(str(content))), body))
                document = SimpleDocTemplate(
                    str(output), pagesize=A4,
                    leftMargin=18 * mm, rightMargin=18 * mm,
                    topMargin=16 * mm, bottomMargin=16 * mm,
                    title=path.stem[:120],
                )
                document.build(story)
            else:
                raise cls.NativeUnavailable("زوج التحويل غير مغطى بالمسار الخفيف.")
        except cls.NativeUnavailable:
            raise
        except ImportError as exc:
            raise cls.NativeUnavailable(f"مكتبة ناقصة: {exc}") from None
        except Exception as exc:
            raise cls.NativeUnavailable(
                f"تعذر التحويل الخفيف: {type(exc).__name__}: {str(exc)[:300]}"
            ) from None

    @staticmethod
    def _publish_atomically(generated: Path, output: Path) -> None:
        try:
            os.link(generated, output)
        except FileExistsError:
            raise FileExistsError(f"ملف الوجهة ظهر أثناء التحويل ولن أستبدله: {output}") from None
        except OSError:
            try:
                fd = os.open(str(output), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            except FileExistsError:
                raise FileExistsError(f"ملف الوجهة موجود بالفعل ولن أستبدله: {output}") from None
            try:
                with os.fdopen(fd, "wb") as target, generated.open("rb") as source_stream:
                    shutil.copyfileobj(source_stream, target)
                    target.flush()
                    os.fsync(target.fileno())
            except Exception:
                try: output.unlink(missing_ok=True)
                except OSError: pass
                raise

    @classmethod
    def convert(cls, source: str | Path, target_format: str) -> tuple[bool, str]:
        path = Path(source).expanduser().resolve()
        target_format = str(target_format).strip().lower().lstrip(".")
        if target_format not in cls.FORMATS:
            return False, "الصيغة المطلوبة غير مدعومة. الصيغ المتاحة: " + ", ".join(cls.supported_formats())
        if not path.is_file():
            return False, "الملف غير موجود."
        if path.suffix.lower().lstrip(".") == target_format:
            return False, f"الملف بالفعل بصيغة {target_format.upper()}."
        output = path.with_suffix("." + target_format)
        if output.exists():
            return False, f"ملف الوجهة موجود بالفعل ولن أستبدله: {output}"
        if cls._is_native_pair(path, target_format):
            try:
                cls._native_input(path, target_format)
                with tempfile.TemporaryDirectory(prefix="loky_convert_", dir=str(path.parent)) as temp_dir:
                    staged = Path(temp_dir) / (path.stem + "." + target_format)
                    cls._convert_native(path, target_format, staged)
                    if not staged.is_file() or staged.stat().st_size == 0:
                        raise cls.NativeUnavailable("لم يُنتج المسار الخفيف ملفًا صالحًا.")
                    try:
                        cls._publish_atomically(staged, output)
                    except FileExistsError as exc:
                        return False, str(exc)
                return True, f"تم إنشاء: {output} (المسار الخفيف المحلي)"
            except cls.NativeUnavailable:
                pass
        executable = shutil.which("soffice") or shutil.which("libreoffice")
        if not executable:
            return False, "تحويل الصيغ يحتاج تثبيت LibreOffice وإضافة soffice إلى PATH."
        try:
            with tempfile.TemporaryDirectory(prefix="loky_convert_", dir=str(path.parent)) as temp_dir:
                result = subprocess.run(
                    [executable, "--headless", "--convert-to", cls.FORMATS[target_format], "--outdir", temp_dir, str(path)],
                    capture_output=True, text=True, timeout=120, check=False, shell=False
                )
                generated = Path(temp_dir) / (path.stem + "." + target_format)
                if result.returncode != 0 or not generated.is_file() or generated.stat().st_size == 0:
                    detail = (result.stderr or result.stdout or "لم يُنشئ LibreOffice ملفًا صالحًا.").strip()
                    return False, detail[:1000]
                try:
                    cls._publish_atomically(generated, output)
                except FileExistsError as exc:
                    return False, str(exc)
            return True, f"تم إنشاء: {output}"
        except subprocess.TimeoutExpired:
            return False, "انتهت مهلة التحويل بعد 120 ثانية."
        except Exception as exc:
            return False, f"تعذر التحويل: {type(exc).__name__}: {exc}"

    @classmethod
    def convert_to_pdf(cls, source: str | Path) -> tuple[bool, str]:
        return cls.convert(source, "pdf")


class ProcessMonitor:
    """Read-only process inventory; reports metrics, not malware verdicts."""
    @staticmethod
    def top_processes(limit: int = 12) -> list[dict[str, Any]]:
        try:
            import psutil
        except ImportError:
            return []
        rows = []
        for process in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "exe"]):
            try:
                info = process.info
                rows.append({
                    "pid": info.get("pid"), "name": info.get("name") or "unknown",
                    "cpu": round(float(info.get("cpu_percent") or 0), 1),
                    "memory": round(float(info.get("memory_percent") or 0), 2),
                    "path": info.get("exe") or "",
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        rows.sort(key=lambda item: (item["cpu"], item["memory"]), reverse=True)
        return rows[:max(1, min(int(limit), 30))]

    @staticmethod
    def suspicious_indicators(limit: int = 30) -> list[dict[str, Any]]:
        """Heuristic indicators only; these are not malware detections."""
        rows = ProcessMonitor.top_processes(100)
        flagged = []
        script_hosts = {"powershell.exe", "wscript.exe", "cscript.exe", "mshta.exe", "rundll32.exe"}
        for row in rows:
            name = str(row.get("name", "")).lower()
            path = str(row.get("path", "")).lower().replace("/", "\\")
            reasons = []
            if name in script_hosts:
                reasons.append("أداة نظام يمكن إساءة استخدامها؛ تحقق من سبب تشغيلها.")
            if "\\temp\\" in path or "\\appdata\\roaming\\" in path:
                reasons.append("البرنامج يعمل من مجلد مؤقت أو Roaming.")
            if reasons:
                flagged.append({**row, "reasons": reasons})
        return flagged[:max(1, min(int(limit), 30))]


def safe_calculate(expression: str) -> float | int:
    """Evaluate only basic arithmetic AST nodes; never eval user text."""
    text = str(expression)
    if len(text) > 200:
        raise ValueError("التعبير طويل جدًا.")
    try:
        tree = ast.parse(text, mode="eval")
    except (SyntaxError, RecursionError, MemoryError) as exc:
        raise ValueError("صيغة العملية الحسابية غير صالحة.") from exc
    allowed_bin = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
    allowed_unary = (ast.UAdd, ast.USub)

    def visit(node):
        if isinstance(node, ast.Expression): return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if abs(node.value) > 10**12: raise ValueError("الرقم أكبر من الحد المسموح.")
            return node.value
        if isinstance(node, ast.BinOp) and isinstance(node.op, allowed_bin):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8: raise ValueError("الأس كبير جدًا.")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError("لا يمكن القسمة على صفر.")
            return {ast.Add: lambda: left + right, ast.Sub: lambda: left - right,
                    ast.Mult: lambda: left * right, ast.Div: lambda: left / right,
                    ast.FloorDiv: lambda: left // right, ast.Mod: lambda: left % right,
                    ast.Pow: lambda: left ** right}[type(node.op)]()
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, allowed_unary):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        raise ValueError("التعبير يحتوي على عملية غير مسموح بها.")

    result = visit(tree)
    if isinstance(result, (int, float)) and abs(result) > 10**18:
        raise ValueError("نتيجة الحساب أكبر من الحد المسموح.")
    return result


class FileSafetyInspector:
    """Static file triage with bounded OOXML preflight; it never opens or executes macros."""
    RISKY_EXTENSIONS = {".exe", ".dll", ".scr", ".msi", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".hta", ".jar", ".com"}
    OFFICE_EXTENSIONS = {".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm"}

    @classmethod
    def inspect(cls, file_path: str | Path) -> dict[str, Any]:
        import hashlib
        path = Path(file_path).expanduser().resolve()
        if not path.is_file(): raise FileNotFoundError(str(path))
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        flags = []
        office_package = None
        extension = path.suffix.lower()
        if extension in cls.RISKY_EXTENSIONS:
            flags.append("امتداد قابل للتنفيذ أو تشغيل أوامر؛ لا تشغّله قبل التحقق من المصدر.")
        if extension in {".xlsm", ".docm", ".pptm"}:
            flags.append("مستند قد يحتوي على وحدات ماكرو.")
        if extension in cls.OFFICE_EXTENSIONS:
            try:
                office_package = inspect_office_package(path).to_dict()
                flags.extend(office_package["warnings"])
            except OfficePackageInspectionError as exc:
                office_package = {"valid": False, "error": str(exc)}
                flags.append("تعذر التحقق من بنية مستند Office: " + str(exc))
        if zipfile.is_zipfile(path):
            try:
                with zipfile.ZipFile(path) as archive:
                    for name in archive.namelist()[:5000]:
                        member = PurePosixPath(name)
                        if member.is_absolute() or ".." in member.parts:
                            flags.append("الأرشيف يحتوي على مسار داخلي غير آمن.")
                            break
            except (OSError, zipfile.BadZipFile):
                flags.append("تعذر فحص بنية الأرشيف بالكامل.")
        report = {"name": path.name, "size": path.stat().st_size,
                  "sha256": digest.hexdigest(), "flags": flags,
                  "verdict": "يحتاج مراجعة" if flags else "لم تظهر مؤشرات بنيوية واضحة"}
        if office_package is not None:
            report["office_package"] = office_package
        return report


class UsageAnalytics:
    """Aggregate local audit event counts; does not inspect document contents."""
    def __init__(self, project_dir: str | Path):
        self.path = Path(project_dir) / "audit_log.jsonl"

    def summary(self, limit: int = 12) -> list[tuple[str, int]]:
        counts: dict[str, int] = {}
        try:
            with self.path.open("r", encoding="utf-8") as stream:
                for line in stream:
                    try:
                        record = json.loads(line)
                        event = str(record.get("event", "unknown"))
                        counts[event] = counts.get(event, 0) + 1
                    except (ValueError, TypeError):
                        continue
        except OSError:
            return []
        return sorted(counts.items(), key=lambda item: item[1], reverse=True)[:max(1, min(limit, 30))]



class SelfAwarenessDashboard:
    """لوحة الوعي الذاتي (النظام 60): قدرات + كتالوج الأنظمة + الحالة الحية.

    الربط الحي صريح فقط: حالة الاتصال تأتي من loky_system_registry.register_runtime،
    ووقت التشغيل من started_at، وآخر الأخطاء من سجل الأخطاء الموحد المنظّف للأسرار
    (observability 24). لا تفترض اتصالًا لم يُسجَّل، ولا تعرض الأسرار من السجل.
    """

    def __init__(self, project_dir: str | Path, error_log: Any | None = None,
                 started_at: datetime | None = None, system_registry: Any | None = None,
                 capability_registry: Any | None = None,
                 resource_provider: Any | None = None):
        self.project_dir = Path(project_dir).resolve()
        # Reuse the application's single capability registry when one is supplied;
        # standalone diagnostics may still construct their own local registry.
        self.capabilities = (
            capability_registry if capability_registry is not None
            else CapabilityRegistry(project_dir)
        )
        self.error_log = error_log
        self.started_at = started_at
        self.resource_provider = resource_provider
        if system_registry is None:
            import loky_system_registry as system_registry
        self.systems = system_registry

    def live_systems_count(self) -> int:
        return int(self.systems.live_runtime_count())

    def uptime_text(self, now: datetime | None = None) -> str:
        if self.started_at is None:
            return "وقت التشغيل: غير مسجّل بعد."
        moment = now or datetime.now().astimezone()
        started = self.started_at
        if (moment.tzinfo is None) != (started.tzinfo is None):
            started = started.replace(tzinfo=None)
            moment = moment.replace(tzinfo=None)
        seconds = max(0, int((moment - started).total_seconds()))
        hours, rem = divmod(seconds, 3600)
        minutes, secs = divmod(rem, 60)
        if hours:
            return f"وقت التشغيل: {hours} ساعة و{minutes} دقيقة."
        return f"وقت التشغيل: {minutes} دقيقة و{secs} ثانية."

    def last_errors_text(self, limit: int = 5) -> str:
        if self.error_log is None:
            return "لم يُوصل سجل الأخطاء بعد (observability 24)."
        return self.error_log.tail(limit)

    def resource_text(self) -> str:
        """Return a bounded, read-only process/resource snapshot when connected."""
        if self.resource_provider is None:
            return "قياس موارد الجهاز: غير موصول."
        try:
            metrics = self.resource_provider()
            if not isinstance(metrics, dict):
                raise TypeError("resource provider must return a mapping")
            cpu = float(metrics["cpu_percent"])
            memory = float(metrics["memory_percent"])
            rss = int(metrics["process_rss_bytes"])
            if not math.isfinite(cpu) or not math.isfinite(memory) or rss < 0:
                raise ValueError("invalid resource metric")
            cpu = min(100.0, max(0.0, cpu))
            memory = min(100.0, max(0.0, memory))
            rss_mib = rss / (1024 * 1024)
        except Exception as error:
            return "تعذر قياس موارد الجهاز: " + type(error).__name__
        return (
            f"الموارد: المعالج {cpu:.1f}% | الذاكرة {memory:.1f}% "
            f"| استهلاك VEIO {rss_mib:.1f} MiB"
        )

    def report(self, now: datetime | None = None) -> str:
        # Sample resources first: a successful provider read may register a live
        # system, so take the live-system count only after that sample.
        resources = self.resource_text()
        summary = self.systems.summary()
        return "\n".join([
            "لوحة الوعي الذاتي — LOKY",
            self.capabilities.summary(),
            "كتالوج الأنظمة: {total} نظامًا | مواصفات فقط: {spec} | متحققة: {verified}".format(
                total=summary["total"], spec=summary["specification_only"], verified=summary["verified"]),
            f"المتصلة حيًا الآن: {self.live_systems_count()} من {summary['total']}",
            self.uptime_text(now),
            resources,
            "آخر الأخطاء:\n" + self.last_errors_text(),
        ])
