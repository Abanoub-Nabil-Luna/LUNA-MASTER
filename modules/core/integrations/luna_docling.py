"""Strictly offline, opt-in PDF layout extraction using Docling.

The normal VEIO document reader remains the lightweight default. This adapter
is invoked only when VEIO_DOCUMENT_BACKEND=docling and requires a pre-fetched,
user-managed model-artifact directory plus Hugging Face offline flags. It never
downloads model weights, enables remote services, or falls back silently.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


class DoclingConfigurationError(RuntimeError):
    """Docling was requested without a fully local, offline configuration."""


class DoclingPDFReader:
    BACKEND_ENV = "VEIO_DOCUMENT_BACKEND"
    ARTIFACTS_ENV = "DOCLING_ARTIFACTS_PATH"
    OFFLINE_ENVIRONMENTS = ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")

    @classmethod
    def configuration(cls) -> Path:
        if str(os.environ.get(cls.BACKEND_ENV, "")).strip().casefold() != "docling":
            raise DoclingConfigurationError(
                "محرك Docling غير محدد. استخدم VEIO_DOCUMENT_BACKEND=docling للاختيار الصريح."
            )

        artifacts_raw = str(os.environ.get(cls.ARTIFACTS_ENV, "")).strip()
        if not artifacts_raw:
            raise DoclingConfigurationError(
                "اختر مجلد نماذج Docling محليًا عبر DOCLING_ARTIFACTS_PATH؛ لا يتم تنزيل الأوزان تلقائيًا."
            )
        artifacts = Path(artifacts_raw).expanduser()
        if artifacts.is_symlink() or not artifacts.is_dir():
            raise DoclingConfigurationError(
                "مجلد نماذج Docling غير موجود أو غير موثوق (رابط رمزي مرفوض)."
            )
        try:
            artifacts = artifacts.resolve(strict=True)
        except OSError:
            raise DoclingConfigurationError("تعذر فتح مجلد نماذج Docling المحلي.") from None

        missing_flags = [
            name for name in cls.OFFLINE_ENVIRONMENTS
            if str(os.environ.get(name, "")).strip().casefold() not in {"1", "true", "yes"}
        ]
        if missing_flags:
            raise DoclingConfigurationError(
                "لتشغيل Docling دون أي تنزيل أو طلب أوزان بعيد، اضبط "
                + " و ".join(missing_flags)
                + " على 1 قبل بدء VEIO."
            )
        return artifacts

    @classmethod
    def read_pdf(cls, file_path: str | Path, max_chars: int = 120_000) -> str:
        path = Path(file_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError("ملف PDF غير موجود.")
        if path.suffix.casefold() != ".pdf":
            raise ValueError("محرك Docling الحالي مخصص لملفات PDF فقط.")
        artifacts = cls.configuration()

        try:
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions
            from docling.document_converter import DocumentConverter, PdfFormatOption
        except ImportError as exc:
            raise RuntimeError(
                "محرك Docling غير مثبت. ثبّته اختياريًا من requirements-docling.txt."
            ) from exc

        try:
            pipeline_options = PdfPipelineOptions(
                do_ocr=False,
                do_table_structure=True,
                generate_page_images=False,
                generate_picture_images=False,
                artifacts_path=str(artifacts),
                enable_remote_services=False,
            )
            converter = DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(
                        pipeline_options=pipeline_options
                    )
                }
            )
            result: Any = converter.convert(str(path))
            document = getattr(result, "document", None)
            if document is None:
                raise RuntimeError("Docling did not return a document.")
            export = getattr(document, "export_to_markdown", None)
            if not callable(export):
                raise RuntimeError("Docling returned a document without Markdown export.")
            content = export()
            if not isinstance(content, str):
                raise RuntimeError("Docling returned an unsupported document representation.")
            text = content.strip()
            # توحيد المرجع مع قارئ pypdf: تصدير Markdown في docling لا يحفظ
            # حدود الصفحات، فنضيف ترويسة إثبات بعدد الصفحات الفعلي إن وُجد
            # في كائن المستند (getattr آمن؛ بلا ترويسة إن غاب العدد).
            pages = getattr(document, "pages", None)
            try:
                page_count = len(pages) if pages is not None else None
            except TypeError:
                page_count = None
            if isinstance(page_count, int) and page_count > 0:
                text = "[قراءة PDF عبر Docling | صفحات: " + str(page_count) + "]\n" + text
            return text[:max(1, min(int(max_chars), 120_000))]
        except DoclingConfigurationError:
            raise
        except Exception as exc:
            # Never include upstream exception text: it may contain local paths.
            raise RuntimeError(
                f"تعذر تحليل PDF عبر Docling دون اتصال ({type(exc).__name__})."
            ) from None
