# -*- coding: utf-8 -*-
"""فحص شامل وآمن لمتطلبات وملفات LOK دون تشغيل الواجهة أو الأجهزة."""
from __future__ import annotations

import ast
import importlib.util
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = {
    "PySide6": "PySide6", "psutil": "psutil", "sounddevice": "sounddevice",
    "edge-tts": "edge_tts", "python-dotenv": "dotenv", "groq": "groq",
    "faster-whisper": "faster_whisper", "Pillow": "PIL", "pypdf": "pypdf",
    "python-docx": "docx", "openpyxl": "openpyxl", "python-pptx": "pptx",
    "mss": "mss", "pyautogui": "pyautogui", "pypdfium2": "pypdfium2",
    "pytesseract": "pytesseract", "xlrd": "xlrd", "OpenCV": "cv2",
}
FILES = [
    "main.py", "modules/core/lok_core.py", "modules/core/lok_capabilities.py",
    "modules/core/lok_assistant_profiles.py", "modules/core/computer_control.py",
    "proactive_engine.py", "autonomous_learning.py", "self_improvement.py", "requirements.txt",
    "requirements-optional.txt", "run_lok.bat",
]
TOOLS = {"Tesseract OCR": "tesseract", "FFmpeg": "ffmpeg", "FFprobe": "ffprobe", "VS Code": "code", "LibreOffice": "soffice"}


def main() -> int:
    print("=" * 58)
    print("LOK — فحص شامل للمشروع")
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
    python_files = list(ROOT.glob("*.py"))
    for group in (ROOT / "modules" / "core", ROOT / "modules" / "study"):
        if group.is_dir():
            python_files.extend(group.glob("*.py"))
    for path in sorted(set(p.resolve() for p in python_files)):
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

    env_file = ROOT / ".env"
    api_configured = False
    if env_file.is_file():
        try:
            api_configured = any(
                line.strip().startswith("GROQ_API_KEY=") and
                line.split("=", 1)[1].strip() and
                line.split("=", 1)[1].strip() != "ضع_مفتاحك_هنا"
                for line in env_file.read_text(encoding="utf-8").splitlines()
            )
        except OSError:
            pass
    print("\n[5] إعداد الذكاء الاصطناعي")
    print("GROQ_API_KEY: " + ("موجود (لم يتم عرض قيمته)" if api_configured else "غير مضبوط في .env"))

    print("\n[6] ملخص")
    print(f"مكتبات ناقصة: {len(missing)} | ملفات ناقصة: {len(missing_files)} | أخطاء Syntax: {len(syntax_errors)} | أدوات خارجية غير موجودة: {len(absent_tools)}")
    print("تنبيه: هذا فحص ملفات واعتماديات؛ لا يختبر الميكروفون أو السماعات أو اتصال API أو تفاعل الواجهة فعليًا.")
    return 1 if missing_files or syntax_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
