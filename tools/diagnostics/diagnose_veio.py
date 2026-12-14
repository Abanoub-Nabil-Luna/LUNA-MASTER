# -*- coding: utf-8 -*-
"""فحص آمن لمتطلبات VEIO ومسارات الوحدات دون تشغيل الواجهة أو الأجهزة."""
from __future__ import annotations

import ast
import importlib.util
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_DISTRIBUTIONS = {
    "pyside6",
    "psutil",
    "python-dotenv",
    "groq",
    "sounddevice",
    "numpy",
}
MODULES = {
    "PySide6": "PySide6",
    "PySide6-WebEngine": "PySide6.QtWebEngineCore",
    "fsrs": "fsrs",
    "psutil": "psutil",
    "sounddevice": "sounddevice",
    "numpy": "numpy",
    "edge-tts": "edge_tts",
    "python-dotenv": "dotenv",
    "groq": "groq",
    "faster-whisper": "faster_whisper",
    "Pillow": "PIL",
    "pypdf": "pypdf",
    "python-docx": "docx",
    "openpyxl": "openpyxl",
    "python-pptx": "pptx",
    "mss": "mss",
    "pyautogui": "pyautogui",
    "pypdfium2": "pypdfium2",
    "pytesseract": "pytesseract",
    "xlrd": "xlrd",
    "OpenCV": "cv2",
    "python-dateutil": "dateutil",
    "tzdata": "tzdata",
    "croniter": "croniter",
    "playwright": "playwright",
    "pywinauto": "pywinauto",
    "pywin32": "win32com",
    "statsforecast": "statsforecast",
    "pdfplumber": "pdfplumber",
    "pdf2image": "pdf2image",
    "defusedxml": "defusedxml",
    "markitdown": "markitdown",
    "google-api-python-client": "googleapiclient",
    "google-auth-oauthlib": "google_auth_oauthlib",
    "google-auth-httplib2": "google_auth_httplib2",
    "openwakeword": "openwakeword",
    "ddgs": "ddgs",
    "kokoro-onnx": "kokoro_onnx",
    "whisperx": "whisperx",
    "qt-material": "qt_material",
    "pyqtdarktheme": "qdarktheme",
    "fastembed": "fastembed",
    "sqlite-vec": "sqlite_vec",
    "mem0ai": "mem0",
    "onnxruntime": "onnxruntime",
    "browser-use": "browser_use",
    "graphiti-core": "graphiti_core",
    "deepeval": "deepeval",
    "litellm": "litellm",
    "pyannote-audio": "pyannote.audio",
    "argostranslate": "argostranslate",
    "rapidocr-onnxruntime": "rapidocr_onnxruntime",
    "piper-tts": "piper",
    "vosk": "vosk",
    "resemblyzer": "resemblyzer",
    "peft": "peft",
    "datasets": "datasets",
    "accelerate": "accelerate",
    "bitsandbytes": "bitsandbytes",
    "duckdb": "duckdb",
    "mediapipe": "mediapipe",
    "reportlab": "reportlab",
    "arabic-reshaper": "arabic_reshaper",
    "python-bidi": "bidi",
    "yt-dlp": "yt_dlp",
    "sympy": "sympy",
    "qrcode[pil]": "qrcode",
    "requests": "requests",
    "mcp": "mcp",
    "PyYAML": "yaml",
}
DISTRIBUTIONS = {
    "PySide6": "pyside6",
    "PySide6-WebEngine": "pyside6-webengine",
    "fsrs": "fsrs",
    "psutil": "psutil",
    "sounddevice": "sounddevice",
    "numpy": "numpy",
    "edge-tts": "edge-tts",
    "python-dotenv": "python-dotenv",
    "groq": "groq",
    "faster-whisper": "faster-whisper",
    "Pillow": "pillow",
    "pypdf": "pypdf",
    "python-docx": "python-docx",
    "openpyxl": "openpyxl",
    "python-pptx": "python-pptx",
    "mss": "mss",
    "pyautogui": "pyautogui",
    "pypdfium2": "pypdfium2",
    "pytesseract": "pytesseract",
    "xlrd": "xlrd",
    "OpenCV": "opencv-python",
    "python-dateutil": "python-dateutil",
    "tzdata": "tzdata",
    "croniter": "croniter",
    "playwright": "playwright",
    "pywinauto": "pywinauto",
    "pywin32": "pywin32",
    "statsforecast": "statsforecast",
    "pdfplumber": "pdfplumber",
    "pdf2image": "pdf2image",
    "defusedxml": "defusedxml",
    "markitdown": "markitdown",
    "google-api-python-client": "google-api-python-client",
    "google-auth-oauthlib": "google-auth-oauthlib",
    "google-auth-httplib2": "google-auth-httplib2",
    "openwakeword": "openwakeword",
    "ddgs": "ddgs",
    "kokoro-onnx": "kokoro-onnx",
    "whisperx": "whisperx",
    "qt-material": "qt-material",
    "pyqtdarktheme": "pyqtdarktheme",
    "fastembed": "fastembed",
    "sqlite-vec": "sqlite-vec",
    "mem0ai": "mem0ai",
    "onnxruntime": "onnxruntime",
    "browser-use": "browser-use",
    "graphiti-core": "graphiti-core",
    "deepeval": "deepeval",
    "litellm": "litellm",
    "pyannote-audio": "pyannote-audio",
    "argostranslate": "argostranslate",
    "rapidocr-onnxruntime": "rapidocr-onnxruntime",
    "piper-tts": "piper-tts",
    "vosk": "vosk",
    "resemblyzer": "resemblyzer",
    "peft": "peft",
    "datasets": "datasets",
    "accelerate": "accelerate",
    "bitsandbytes": "bitsandbytes",
    "duckdb": "duckdb",
    "mediapipe": "mediapipe",
    "reportlab": "reportlab",
    "arabic-reshaper": "arabic-reshaper",
    "python-bidi": "python-bidi",
    "yt-dlp": "yt-dlp",
    "sympy": "sympy",
    "qrcode[pil]": "qrcode",
    "requests": "requests",
    "mcp": "mcp",
    "PyYAML": "pyyaml",
}
FILES = [
    "main.py",
    "modules/core/lok_core.py",
    "modules/core/lok_capabilities.py",
    "modules/core/lok_assistant_profiles.py",
    "modules/core/computer_control.py",
    "modules/core/loky_foundation.py",
    "modules/core/loky_v5_capabilities.py",
    "modules/study/loky_study_suite.py",
    "modules/study/loky_media_study_tools.py",
    "modules/learning/proactive_engine.py",
    "modules/learning/autonomous_learning.py",
    "modules/learning/self_improvement.py",
    "lok_ui_kit.py",
    "modules/company/luna_company/governance.py",
    "data/catalogs/LOKY_V5_CAPABILITIES_100.json",
    "VEIO.spec",
    "pytest.ini",
    "requirements.txt",
    "requirements-optional.txt",
    "run_veio.bat",
]
TOOLS = {
    "Tesseract OCR": "tesseract",
    "FFmpeg": "ffmpeg",
    "FFprobe": "ffprobe",
    "VS Code": "code",
    "LibreOffice": "soffice",
}


def _distribution_name(label: str) -> str:
    """Return the pip distribution name corresponding to a displayed module."""
    return DISTRIBUTIONS.get(label, label.lower()).replace("_", "-").lower()


def main() -> int:
    print("=" * 58)
    print("VEIO — فحص شامل للمشروع")
    print("Python:", sys.version.split()[0], "|", sys.executable)
    environment = (
        "virtual environment"
        if sys.prefix != sys.base_prefix
        else "system Python (ليس بيئة VEIO الافتراضية)"
    )
    print("بيئة التشغيل:", environment)
    print("=" * 58)

    print("\n[1] المكتبات")
    missing_core: list[tuple[str, str]] = []
    missing_optional: list[tuple[str, str]] = []
    for label, module in MODULES.items():
        distribution = _distribution_name(label)
        is_core = distribution in CORE_DISTRIBUTIONS
        try:
            found = importlib.util.find_spec(module) is not None
        except (ImportError, ValueError):
            found = False

        if found:
            print("OK      " + label)
        elif is_core:
            print("MISSING (أساسية) " + label)
            missing_core.append((label, distribution))
        else:
            print("MISSING (اختيارية) " + label)
            missing_optional.append((label, distribution))

    print("\n[2] ملفات المشروع")
    missing_files = []
    for name in FILES:
        exists = (ROOT / name).is_file()
        print(("OK      " if exists else "MISSING ") + name)
        if not exists:
            missing_files.append(name)

    print("\n[3] فحص Syntax")
    syntax_errors = []
    python_files = [ROOT / "main.py"]
    for source_root in (ROOT / "modules", ROOT / "tests", ROOT / "tools"):
        if source_root.is_dir():
            python_files.extend(source_root.rglob("*.py"))
    for path in sorted(set(p.resolve() for p in python_files if p.is_file())):
        try:
            ast.parse(
                path.read_text(encoding="utf-8-sig"),
                filename=str(path.relative_to(ROOT)),
            )
            print("OK      " + str(path.relative_to(ROOT)))
        except (SyntaxError, UnicodeError, OSError) as exc:
            syntax_errors.append((str(path.relative_to(ROOT)), str(exc)))
            print("ERROR   " + str(path.relative_to(ROOT)) + ": " + str(exc))

    print("\n[4] البرامج الخارجية")
    absent_tools = []
    for label, command in TOOLS.items():
        path = shutil.which(command)
        print(("FOUND   " + label + ": " + path) if path else ("NOT FOUND " + label))
        if not path:
            absent_tools.append(label)

    print("\n[5] إعداد الذكاء الاصطناعي")
    configured = set()
    env_file = ROOT / ".env"
    if env_file.is_file():
        try:
            for line in env_file.read_text(encoding="utf-8-sig").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                key, value = stripped.split("=", 1)
                if (
                    key.strip()
                    in {"GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY"}
                    and value.strip().strip("'\"")
                ):
                    configured.add(key.strip())
        except OSError:
            pass
    configured.update(
        key
        for key in ("GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY")
        if os.getenv(key, "").strip()
    )
    print(
        "مزود مضبوط: "
        + (
            ", ".join(sorted(configured))
            + " (لم يتم عرض المفاتيح)"
            if configured
            else "لم يتم العثور على مفتاح في .env أو البيئة"
        )
    )

    print("\n[6] ملخص")
    print(
        "مكتبات أساسية ناقصة: "
        f"{len(missing_core)} | مكتبات اختيارية ناقصة: {len(missing_optional)} "
        f"| ملفات ناقصة: {len(missing_files)} | أخطاء Syntax: {len(syntax_errors)} "
        f"| أدوات خارجية غير موجودة: {len(absent_tools)}"
    )

    if missing_core:
        print("\nيلزم إصلاح المكتبات الأساسية قبل تشغيل VEIO:")
        print("  python tools\\install_requirements.py")

    if missing_optional:
        optional_flags = " ".join(
            f"--optional-package {name}"
            for name in sorted({distribution for _, distribution in missing_optional})
        )
        print("\nهذه الإضافات اختيارية؛ ثبّت المطلوب منها فقط:")
        print(f"  python tools\\install_requirements.py {optional_flags}")
        print("يمكن تركها دون تثبيت؛ الميزات المرتبطة بها لن تكون متاحة.")

    if absent_tools:
        print("\nالبرامج الخارجية غير الموجودة اختيارية ولا تمنع بدء VEIO:")
        print("  " + ", ".join(absent_tools))

    print(
        "\nهذا فحص ثابت للملفات والاعتماديات؛ لا يختبر الأجهزة أو الاتصال "
        "بمزود الذكاء الاصطناعي أو تفاعل الواجهة."
    )
    return 1 if missing_core or missing_files or syntax_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
