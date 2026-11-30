# -*- coding: utf-8 -*-
"""فحص آمن لمتطلبات LUNA ومسارات الوحدات دون تشغيل الواجهة أو الأجهزة."""
from __future__ import annotations
import ast
import importlib.util
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULES = {
    "PySide6": "PySide6", "psutil": "psutil", "sounddevice": "sounddevice",
    "edge-tts": "edge_tts", "python-dotenv": "dotenv", "groq": "groq",
    "faster-whisper": "faster_whisper", "Pillow": "PIL", "pypdf": "pypdf",
    "python-docx": "docx", "openpyxl": "openpyxl", "python-pptx": "pptx",
    "mss": "mss", "pyautogui": "pyautogui", "pypdfium2": "pypdfium2",
    "pytesseract": "pytesseract", "xlrd": "xlrd", "OpenCV": "cv2",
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
    "modules/ui/lok_ui_kit.py",
    "modules/company/luna_company/governance.py",
    "data/catalogs/LOKY_V5_CAPABILITIES_100.json",
    "LUNA.spec", "pytest.ini", "requirements.txt",
    "requirements-optional.txt", "run_luna.bat",
]
TOOLS = {
    "Tesseract OCR": "tesseract", "FFmpeg": "ffmpeg",
    "FFprobe": "ffprobe", "VS Code": "code", "LibreOffice": "soffice",
}


def main() -> int:
    print("=" * 58)
    print("LUNA Frost — فحص شامل للمشروع")
    print("Python:", sys.version.split()[0], "|", sys.executable)
    print("=" * 58)

    print("\n[1] المكتبات")
    missing = []
    for label, module in MODULES.items():
        try:
            found = importlib.util.find_spec(module) is not None
        except (ImportError, ValueError):
            found = False
        print(("OK      " if found else "MISSING ") + label)
        if not found:
            missing.append(label)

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
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path.relative_to(ROOT)))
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
                if key.strip() in {"GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY"} and value.strip().strip("'\""):
                    configured.add(key.strip())
        except OSError:
            pass
    configured.update(key for key in ("GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY") if os.getenv(key, "").strip())
    print("مزود مضبوط: " + (", ".join(sorted(configured)) + " (لم يتم عرض المفاتيح)" if configured else "لم يتم العثور على مفتاح في .env أو البيئة"))

    print("\n[6] ملخص")
    print(f"مكتبات ناقصة: {len(missing)} | ملفات ناقصة: {len(missing_files)} | أخطاء Syntax: {len(syntax_errors)} | أدوات خارجية غير موجودة: {len(absent_tools)}")
    print("هذا فحص ثابت للملفات والاعتماديات؛ لا يختبر الأجهزة أو الاتصال بمزود الذكاء الاصطناعي أو تفاعل الواجهة.")
    return 1 if missing_files or syntax_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
