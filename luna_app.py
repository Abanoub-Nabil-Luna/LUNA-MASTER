import asyncio
import base64
from contextlib import contextmanager
import html
import io
import json
import math
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

import requests
from luna_ui.theme import FROST_TOKENS
from PySide6.QtCore import Qt, QTimer, Signal, QObject, QRect, QEvent, QSize, QPoint
from PySide6.QtGui import (
    QColor, QGuiApplication, QPixmap, QPainter, QPen, QCursor,
    QLinearGradient, QRadialGradient, QFont, QPainterPath,
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit,
    QPushButton, QLabel, QMessageBox, QDialog, QComboBox, QCheckBox,
    QListWidget, QListWidgetItem, QDialogButtonBox, QTextBrowser, QTabWidget,
    QFormLayout, QInputDialog, QRubberBand, QFrame, QFileDialog,
)

try:
    import keyboard
except ImportError:
    keyboard = None

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    import numpy as np
    import sounddevice as sd
except ImportError:
    np = None
    sd = None

try:
    import edge_tts
    import pygame
except ImportError:
    edge_tts = None
    pygame = None

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None

try:
    import keyring
except ImportError:
    keyring = None

try:
    import mss
    from PIL import Image
except ImportError:
    mss = None
    Image = None

APP_NAME = "LUNA"
CONFIG_DIR = Path.home() / ".luna_ai"
CONFIG_FILE = CONFIG_DIR / "config.json"
DB_FILE = CONFIG_DIR / "luna_memory.db"
TEST_MODE = "--test" in sys.argv
PASSWORD_PATTERNS = (
    r"\bpassword\b", r"\bpasswd\b", r"\bpasscode\b", r"\bpwd\s*=",
    r"كلمة\s*(?:المرور|السر)", r"رمز\s*المرور",
)

THEMES = {
    "LUNA Frost": {"bg": "#eaf4ff", "card": "#d8e9fb", "text": "#17304f", "accent": "#438fe8", "border": "#bed3ea", "input": "#eff7ff"},
    "Neon Cyan": {"bg": "#07131c", "card": "#102431", "text": "#e0f7ff", "accent": "#27d4ef", "border": "#14677a", "input": "#0a1c27"},
    "Midnight Purple": {"bg": "#100d1c", "card": "#201a35", "text": "#f0eaff", "accent": "#ae87ff", "border": "#543b83", "input": "#19142a"},
    "Warm Gold": {"bg": "#17130f", "card": "#2b241a", "text": "#fff3d4", "accent": "#eab65a", "border": "#715323", "input": "#211c16"},
    "Emerald Green": {"bg": "#081710", "card": "#12271b", "text": "#e5fff0", "accent": "#48d694", "border": "#246b49", "input": "#0d2017"},
    "Light Clean": {"bg": "#f4f6fa", "card": "#ffffff", "text": "#172033", "accent": "#3568db", "border": "#d7dce7", "input": "#edf0f6"},
}

DESIGN_TOKENS = {
    "spacing": {"xs": 4, "sm": 8, "md": 16, "lg": 24, "xl": 32},
    "radius": {"sm": 8, "md": 14, "lg": 20, "xl": 28},
    "shadow": {"card": 120, "float": 180, "dialog": 220},
    "motion": {"hover": 120, "panel": 220, "modal": 260},
    "icon": {"sm": 16, "md": 20, "lg": 24},
    "glass": {"surface": 224, "panel": 208, "floating": 238, "dialog": 244},
}
PROVIDERS = {
    "Gemini": ("gemini", "gemini-2.5-flash"),
    "OpenAI": ("openai", "gpt-4o-mini"),
    "Groq": ("groq", "llama-3.3-70b-versatile"),
    "OpenRouter": ("openrouter", "openai/gpt-4o-mini"),
}
OPENAI_ENDPOINTS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
}


def load_config():
    defaults = {
        "provider": "Gemini", "model": "gemini-2.5-flash", "theme": "LUNA Frost",
        "persona": "ودود", "proactive_interval": 60, "proactive_enabled": False,
        "gaming_mode": False, "incognito": False, "focus_mode": False,
        "wake_word_enabled": False, "voice_enabled": True, "web_search_enabled": False,
        "voice_language": "ar-SA",
    }
    legacy_key = None
    if CONFIG_FILE.exists():
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("ملف الإعدادات غير صالح.")
        legacy_key = data.pop("api_key", None) or data.pop("legacy_api_key", None)
        provider_names = {provider.lower(): name for name, (provider, _) in PROVIDERS.items()}
        configured_provider = data.get("provider")
        if isinstance(configured_provider, str) and configured_provider.lower() in provider_names:
            data["provider"] = provider_names[configured_provider.lower()]
        defaults.update(data)
    if defaults["provider"] not in PROVIDERS:
        defaults["provider"] = "Gemini"
    if defaults["theme"] not in THEMES:
        defaults["theme"] = "LUNA Frost"
    if legacy_key:
        if keyring is None:
            raise RuntimeError("عُثر على مفتاح قديم غير مشفر؛ ثبّت keyring لنقله بأمان.")
        keyring.set_password("LUNA", defaults["provider"], legacy_key)
        save_config(defaults)
    return defaults


def save_config(config):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    temporary = CONFIG_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(CONFIG_FILE)


def api_key_for(provider):
    if keyring is None:
        raise RuntimeError("تخزين المفاتيح غير متاح؛ ثبّت keyring.")
    return keyring.get_password("LUNA", provider)


def save_api_key(provider, value):
    if keyring is None:
        raise RuntimeError("تعذر تحميل keyring؛ ثبّت المتطلبات قبل حفظ المفتاح بأمان.")
    if value.strip():
        keyring.set_password("LUNA", provider, value.strip())


def init_db():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with db_connection() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS memory "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE, value TEXT, created TEXT)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS chat "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, text TEXT, ts TEXT)"
        )


@contextmanager
def db_connection():
    conn = sqlite3.connect(DB_FILE)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def memory_rows():
    with db_connection() as conn:
        return conn.execute("SELECT id, key, value, created FROM memory ORDER BY id DESC").fetchall()


def save_memory(key, value, memory_id=None):
    key, value = key.strip(), value.strip()
    if not key or not value:
        raise ValueError("يجب إدخال عنوان ومحتوى للذكرى.")
    with db_connection() as conn:
        if memory_id is None:
            conn.execute(
                "INSERT INTO memory (key, value, created) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, created=excluded.created",
                (key, value, time.strftime("%Y-%m-%d %H:%M")),
            )
        else:
            conn.execute("UPDATE memory SET key=?, value=? WHERE id=?", (key, value, memory_id))


def delete_memory(memory_id):
    with db_connection() as conn:
        conn.execute("DELETE FROM memory WHERE id=?", (memory_id,))


def store_chat(role, text):
    with db_connection() as conn:
        conn.execute(
            "INSERT INTO chat (role, text, ts) VALUES (?, ?, ?)",
            (role, text, time.strftime("%Y-%m-%d %H:%M:%S")),
        )


def recent_chat(limit=12):
    with db_connection() as conn:
        rows = conn.execute(
            "SELECT role, text FROM chat ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [{"role": role, "content": text} for role, text in reversed(rows)]


def clear_chat_history():
    with db_connection() as conn:
        conn.execute("DELETE FROM chat")


def chat_count():
    with db_connection() as conn:
        row = conn.execute("SELECT COUNT(*) FROM chat").fetchone()
    return int(row[0] if row else 0)


def capture_screen(region=None):
    if mss is None or Image is None:
        raise RuntimeError("التقاط الشاشة غير متاح؛ ثبّت mss و Pillow.")
    with mss.mss() as screen:
        monitor = region or screen.monitors[1]
        shot = screen.grab(monitor)
        image = Image.frombytes("RGB", shot.size, shot.rgb)
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=82)
    return output.getvalue()


def web_search(query, limit=5):
    if DDGS is None:
        raise RuntimeError("البحث الحي غير متاح؛ ثبّت duckduckgo-search.")
    results = DDGS().text(query, max_results=limit)
    items = list(results or [])
    if not items:
        return "لم يُعثر على نتائج."
    return "\n".join(
        "{}. {}\n{}\n{}".format(
            i, item.get("title", "نتيجة"),
            item.get("body", ""), item.get("href", ""),
        )
        for i, item in enumerate(items, 1)
    )


AGENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Open one of the supported Windows apps: notepad, calculator, explorer, paint, browser.",
            "parameters": {"type": "object", "properties": {"app": {"type": "string", "enum": ["notepad", "calculator", "explorer", "paint", "browser"]}}, "required": ["app"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the live web and return results with source URLs.",
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "organize_downloads",
            "description": "Move files in the user's Downloads folder into type-based folders. Requires explicit user confirmation.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_document",
            "description": "Create a new UTF-8 text file inside the user's Documents folder. Never overwrite an existing file; requires confirmation.",
            "parameters": {"type": "object", "properties": {"filename": {"type": "string"}, "content": {"type": "string"}}, "required": ["filename", "content"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": "Type ordinary, non-sensitive text into the currently focused application. Requires confirmation. Never type credentials or passwords.",
            "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
        },
    },
]

GEMINI_FUNCTIONS = [
    {
        "name": item["function"]["name"],
        "description": item["function"]["description"],
        "parameters": item["function"]["parameters"],
    }
    for item in AGENT_TOOLS
]


class AIClient:
    def __init__(self, config):
        self.provider = config["provider"]
        self.model = config["model"].strip()
        self.api_key = api_key_for(self.provider)
        if not self.api_key:
            raise RuntimeError("لم يُحفظ مفتاح API لهذا المزود. افتح الإعدادات وأدخله أولًا.")
        if not self.model:
            raise RuntimeError("اسم النموذج فارغ.")

    def chat(self, messages, image=None, use_tools=False):
        if self.provider == "Gemini":
            return self._gemini(messages, image, use_tools)
        return self._openai(messages, image, use_tools)

    def _openai(self, messages, image, use_tools):
        endpoint = OPENAI_ENDPOINTS[self.provider.lower()]
        payload_messages = [dict(message) for message in messages]
        if image:
            last = payload_messages[-1]
            text = last.get("content", "")
            last["content"] = [
                {"type": "text", "text": text},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")}},
            ]
        payload = {"model": self.model, "messages": payload_messages, "temperature": 0.6}
        if use_tools:
            payload["tools"] = AGENT_TOOLS
            payload["tool_choice"] = "auto"
        response = requests.post(
            endpoint,
            headers={"Authorization": "Bearer " + self.api_key, "Content-Type": "application/json"},
            json=payload,
            timeout=90,
        )
        if not response.ok:
            raise RuntimeError("خطأ API {}: {}".format(response.status_code, response.text[:800]))
        data = response.json()
        message = data["choices"][0]["message"]
        calls = []
        for call in message.get("tool_calls", []):
            try:
                arguments = json.loads(call["function"]["arguments"])
            except (ValueError, KeyError) as exc:
                raise RuntimeError("أعاد النموذج وسيط أداة غير صالح.") from exc
            calls.append({
                "id": call["id"], "name": call["function"]["name"],
                "arguments": arguments,
            })
        return message.get("content") or "", calls

    def _gemini(self, messages, image, use_tools):
        contents = []
        last_user_added_image = False
        for message in messages:
            role = message["role"]
            if role == "system":
                continue
            if role == "tool":
                try:
                    result = json.loads(message.get("content", "{}"))
                except ValueError:
                    result = {"result": message.get("content", "")}
                contents.append({
                    "role": "user",
                    "parts": [{"functionResponse": {"name": message["name"], "response": result}}],
                })
                continue
            if role == "assistant" and message.get("tool_calls"):
                parts = []
                for call in message["tool_calls"]:
                    function = call["function"]
                    parts.append({
                        "functionCall": {
                            "name": function["name"],
                            "args": json.loads(function["arguments"]),
                        }
                    })
                contents.append({"role": "model", "parts": parts})
                continue
            gemini_role = "model" if role == "assistant" else "user"
            parts = [{"text": message.get("content", "")}]
            if image and role == "user" and not last_user_added_image and message is messages[-1]:
                parts.append({
                    "inlineData": {
                        "mimeType": "image/jpeg",
                        "data": base64.b64encode(image).decode("ascii"),
                    }
                })
                last_user_added_image = True
            contents.append({"role": gemini_role, "parts": parts})
        system = next((m["content"] for m in messages if m["role"] == "system"), "")
        payload = {"contents": contents, "systemInstruction": {"parts": [{"text": system}]}}
        if use_tools:
            payload["tools"] = [{"functionDeclarations": GEMINI_FUNCTIONS}]
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
        ).format(self.model)
        response = requests.post(
            url, headers={"x-goog-api-key": self.api_key}, json=payload, timeout=90,
        )
        if not response.ok:
            raise RuntimeError("خطأ Gemini API {}: {}".format(response.status_code, response.text[:800]))
        candidate = response.json()["candidates"][0]["content"]["parts"]
        text_parts, calls = [], []
        for part in candidate:
            if "text" in part:
                text_parts.append(part["text"])
            if "functionCall" in part:
                function = part["functionCall"]
                calls.append({
                    "id": function["name"] + "-" + str(len(calls)),
                    "name": function["name"], "arguments": function.get("args", {}),
                })
        return "\n".join(text_parts), calls


class WorkSignals(QObject):
    completed = Signal(str, str)
    failed = Signal(str, str)
    status = Signal(str)
    tool_confirmation = Signal(object)
    wake = Signal(str)


def system_prompt(config, memories, web_context=""):
    personas = {
        "احترافي": "استخدم أسلوبًا مهنيًا واضحًا ومباشرًا.",
        "ودود": "كن ودودًا وطبيعيًا.",
        "مختصر": "أجب بإيجاز مع الحفاظ على الدقة.",
    }
    memory_text = "\n".join("- {}: {}".format(key, value) for _, key, value, _ in memories)
    return (
        "أنت LUNA، مساعد مكتبي. أجب بلغة المستخدم وبمعلومات دقيقة. "
        "لا تطلب أو تكشف كلمات المرور أو بيانات الاعتماد. لا تدّع تنفيذ إجراء لم يحدث. "
        "{}\nالذكريات التي أضافها المستخدم:\n{}\n{}".format(
            personas.get(config.get("persona"), personas["ودود"]),
            memory_text or "لا توجد ذكريات محفوظة.",
            ("نتائج البحث الحي؛ اذكر روابط المصادر عند استخدامها:\n" + web_context) if web_context else "",
        )
    )


def require_safe_text(text):
    if any(re.search(pattern, text, re.IGNORECASE) for pattern in PASSWORD_PATTERNS):
        raise ValueError("تم منع هذا الإجراء لأن النص يبدو أنه يحتوي على بيانات اعتماد أو كلمة مرور.")
    return text


def color_with_alpha(color, alpha):
    value = QColor(color)
    return "rgba({}, {}, {}, {})".format(value.red(), value.green(), value.blue(), alpha)


def open_supported_app(app):
    commands = {
        "notepad": ["notepad.exe"],
        "calculator": ["calc.exe"],
        "paint": ["mspaint.exe"],
    }
    if app == "explorer":
        subprocess.Popen(["explorer.exe", str(Path.home())])
    elif app == "browser":
        webbrowser.open("https://www.google.com")
    elif app in commands:
        subprocess.Popen(commands[app])
    else:
        raise ValueError("هذا التطبيق غير مسموح به.")
    return "تم فتح {}.".format(app)


def organize_downloads():
    downloads = Path.home() / "Downloads"
    if not downloads.is_dir():
        raise RuntimeError("مجلد Downloads غير موجود.")
    groups = {
        "Images": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"},
        "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".ppt", ".pptx", ".xls", ".xlsx"},
        "Videos": {".mp4", ".mov", ".mkv", ".avi"},
        "Audio": {".mp3", ".wav", ".m4a", ".flac"},
        "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    }
    moved = 0
    for path in downloads.iterdir():
        if not path.is_file():
            continue
        folder = next((name for name, extensions in groups.items() if path.suffix.lower() in extensions), "Other")
        destination_dir = downloads / folder
        destination_dir.mkdir(exist_ok=True)
        destination = destination_dir / path.name
        if destination.exists():
            stem, suffix, index = path.stem, path.suffix, 1
            while destination.exists():
                destination = destination_dir / "{} ({}){}".format(stem, index, suffix)
                index += 1
        path.rename(destination)
        moved += 1
    return "نُظّم {} ملفًا داخل مجلد Downloads.".format(moved)


def create_document(filename, content):
    require_safe_text(content)
    name = Path(filename).name
    if not name or name in (".", "..") or Path(name).suffix.lower() not in (".txt", ".md"):
        raise ValueError("اسم الملف يجب أن ينتهي بـ .txt أو .md.")
    documents = Path.home() / "Documents"
    documents.mkdir(parents=True, exist_ok=True)
    target = documents / name
    if target.exists():
        raise FileExistsError("الملف موجود بالفعل؛ لن تتم الكتابة فوقه.")
    target.write_text(content, encoding="utf-8")
    return "أُنشئ الملف: {}".format(target)


def type_text(text):
    require_safe_text(text)
    if keyboard is None:
        raise RuntimeError("ميزة الكتابة غير متاحة؛ ثبّت مكتبة keyboard.")
    keyboard.write(text, delay=0.01)
    return "تمت كتابة النص في النافذة النشطة."


def tool_needs_confirmation(name):
    return name in {"organize_downloads", "create_document", "type_text"}


def execute_tool(name, arguments):
    if name == "open_app":
        return open_supported_app(arguments.get("app", ""))
    if name == "search_web":
        return web_search(arguments.get("query", ""), 5)
    if name == "organize_downloads":
        return organize_downloads()
    if name == "create_document":
        return create_document(arguments.get("filename", ""), arguments.get("content", ""))
    if name == "type_text":
        return type_text(arguments.get("text", ""))
    raise ValueError("طلب النموذج أداة غير مسموح بها.")


def confirmation_summary(name, arguments):
    if name == "organize_downloads":
        return "نقل الملفات داخل Downloads إلى مجلدات حسب نوعها. لن تُحذف الملفات."
    if name == "create_document":
        return "إنشاء ملف جديد داخل Documents باسم {!r} (لن تتم الكتابة فوق ملف موجود).".format(arguments.get("filename", ""))
    if name == "type_text":
        text = arguments.get("text", "")
        return "كتابة النص التالي في النافذة النشطة:\n\n{}".format(text[:1000])
    return "تنفيذ الإجراء: {}".format(name)


class AssistantWorker(threading.Thread):
    def __init__(self, signals, config, prompt, mode="chat", image=None, web=False):
        super().__init__(daemon=True)
        self.signals = signals
        self.config = dict(config)
        self.prompt = prompt
        self.mode = mode
        self.image = image
        self.web = web

    def request_confirmation(self, name, arguments):
        event = threading.Event()
        response = {"approved": False}
        payload = {
            "event": event, "response": response,
            "name": name, "arguments": arguments,
            "summary": confirmation_summary(name, arguments),
        }
        self.signals.tool_confirmation.emit(payload)
        if not event.wait(180):
            raise TimeoutError("انتهت مهلة تأكيد الإجراء.")
        if not response["approved"]:
            return "رفض المستخدم تنفيذ الإجراء."
        self.signals.status.emit("ينفذ…")
        return execute_tool(name, arguments)

    def run(self):
        try:
            self.signals.status.emit("يفكر…")
            memories = memory_rows()
            web_context = web_search(self.prompt) if self.web else ""
            system = system_prompt(self.config, memories, web_context)
            messages = [{"role": "system", "content": system}]
            if not self.config.get("incognito"):
                history = recent_chat()
                if history and history[-1]["role"] == "user" and history[-1]["content"] == self.prompt:
                    history.pop()
                messages.extend(history)
            messages.append({"role": "user", "content": self.prompt})
            client = AIClient(self.config)
            use_tools = self.mode == "agent"
            answer = ""
            for _ in range(6):
                text, calls = client.chat(messages, self.image, use_tools)
                if not calls:
                    answer = text.strip()
                    break
                if text.strip():
                    messages.append({"role": "assistant", "content": text})
                if self.config["provider"] != "Gemini":
                    assistant_message = {"role": "assistant"}
                    if text:
                        assistant_message["content"] = text
                    assistant_message["tool_calls"] = [
                        {
                            "id": call["id"], "type": "function",
                            "function": {"name": call["name"], "arguments": json.dumps(call["arguments"], ensure_ascii=False)},
                        } for call in calls
                    ]
                    messages.append(assistant_message)
                else:
                    messages.append({
                        "role": "assistant", "content": "",
                        "tool_calls": [
                            {
                                "id": call["id"],
                                "function": {"name": call["name"], "arguments": json.dumps(call["arguments"], ensure_ascii=False)},
                            } for call in calls
                        ],
                    })
                for call in calls:
                    name, arguments = call["name"], call["arguments"]
                    if tool_needs_confirmation(name):
                        result = self.request_confirmation(name, arguments)
                    else:
                        self.signals.status.emit("ينفذ…")
                        result = execute_tool(name, arguments)
                    messages.append({
                        "role": "tool", "tool_call_id": call["id"],
                        "name": name, "content": json.dumps({"result": result}, ensure_ascii=False),
                    })
            if not answer:
                answer = "وصلت إلى حد خطوات الوكيل لهذه المهمة. أرسل متابعة لإكمالها."
            self.signals.completed.emit(answer, self.mode)
        except Exception as exc:
            self.signals.failed.emit(str(exc), self.mode)
        finally:
            self.signals.status.emit("جاهز")


class VoiceOutput:
    @staticmethod
    def speak(text):
        if edge_tts is None or pygame is None:
            return
        async def generate(path):
            voice = "ar-SA-ZariyahNeural" if re.search(r"[\u0600-\u06ff]", text) else "en-US-AriaNeural"
            await edge_tts.Communicate(text[:3500], voice).save(path)

        filename = None
        try:
            handle = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            filename = handle.name
            handle.close()
            asyncio.run(generate(filename))
            pygame.mixer.init()
            pygame.mixer.music.load(filename)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                time.sleep(0.1)
        except Exception as exc:
            print("LUNA TTS:", exc, file=sys.stderr)
        finally:
            if filename and os.path.exists(filename):
                try:
                    os.unlink(filename)
                except OSError:
                    pass


class RegionSelector(QWidget):
    selected = Signal(object)
    cancelled = Signal()

    def __init__(self, image_bytes):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowState(Qt.WindowState.WindowFullScreen)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setWindowOpacity(0.96)
        self.setStyleSheet("background: rgba(15, 17, 26, 220);")
        self.pixmap = QPixmap()
        self.pixmap.loadFromData(image_bytes)
        self.image_bytes = image_bytes
        self.origin = None
        self.band = QRubberBand(QRubberBand.Shape.Rectangle, self)
        self.show()
        self.raise_()
        self.activateWindow()

    def paintEvent(self, event):
        painter = QPainter(self)
        if not self.pixmap.isNull():
            painter.setOpacity(0.28)
            painter.drawPixmap(self.rect(), self.pixmap)
        painter.setPen(QPen(QColor("#ffffff")))
        painter.drawText(24, 36, "اسحب لتحديد منطقة — Esc للإلغاء")

    def mousePressEvent(self, event):
        self.origin = event.position().toPoint()
        self.band.setGeometry(QRect(self.origin, self.origin))
        self.band.show()

    def mouseMoveEvent(self, event):
        if self.origin is not None:
            self.band.setGeometry(QRect(self.origin, event.position().toPoint()).normalized())

    def mouseReleaseEvent(self, event):
        rect = self.band.geometry()
        if rect.width() < 12 or rect.height() < 12:
            self.cancelled.emit()
            self.close()
            return
        ratio_x = self.pixmap.width() / max(1, self.width())
        ratio_y = self.pixmap.height() / max(1, self.height())
        left, top = int(rect.x() * ratio_x), int(rect.y() * ratio_y)
        right, bottom = int((rect.x() + rect.width()) * ratio_x), int((rect.y() + rect.height()) * ratio_y)
        image = Image.open(io.BytesIO(self.image_bytes)).convert("RGB")
        image = image.crop((left, top, right, bottom))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=82)
        self.selected.emit(buffer.getvalue())
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.cancelled.emit()
            self.close()


class EdgeGlow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.color = QColor("#7098ff")
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.hide)

    def activate(self, color):
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        self.color = QColor(color)
        self.setGeometry(screen.geometry())
        self.show()
        self.raise_()
        self.timer.start(1100)

    def paintEvent(self, event):
        painter = QPainter(self)
        for rect, start, end in (
            (QRect(0, 0, self.width(), 110), (0, 0), (0, 110)),
            (QRect(0, self.height() - 110, self.width(), 110), (0, self.height()), (0, self.height() - 110)),
            (QRect(0, 0, 110, self.height()), (0, 0), (110, 0)),
            (QRect(self.width() - 110, 0, 110, self.height()), (self.width(), 0), (self.width() - 110, 0)),
        ):
            gradient = QLinearGradient(*start, *end)
            outer = QColor(self.color)
            outer.setAlpha(100)
            inner = QColor(self.color)
            inner.setAlpha(0)
            gradient.setColorAt(0, outer)
            gradient.setColorAt(1, inner)
            painter.fillRect(rect, gradient)


class SettingsDialog(QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إعدادات LUNA")
        self.setMinimumSize(620, 480)
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        ai_tab = QWidget()
        ai_layout = QVBoxLayout(ai_tab)
        ai_form = QFormLayout()
        self.provider = QComboBox()
        self.provider.addItems(PROVIDERS.keys())
        self.provider.setCurrentText(config["provider"])
        self.model = QLineEdit(config["model"])
        self.api_key = QLineEdit()
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key.setPlaceholderText("اتركه فارغًا للاحتفاظ بالمفتاح المحفوظ")
        self.persona = QComboBox()
        self.persona.addItems(["احترافي", "ودود", "مختصر"])
        self.persona.setCurrentText(config.get("persona", "ودود"))
        ai_form.addRow("مزود الذكاء الاصطناعي", self.provider)
        ai_form.addRow("اسم النموذج", self.model)
        ai_form.addRow("مفتاح API", self.api_key)
        ai_form.addRow("الشخصية", self.persona)
        ai_layout.addLayout(ai_form)
        note = QLabel("يدعم Gemini وOpenAI وGroq وOpenRouter. يلزم مفتاح صالح واتصال إنترنت.")
        note.setWordWrap(True)
        ai_layout.addWidget(note)
        ai_layout.addStretch(1)
        tabs.addTab(ai_tab, "النماذج")

        voice_tab = QWidget()
        voice_layout = QVBoxLayout(voice_tab)
        self.voice_enabled = QCheckBox("تفعيل الرد الصوتي")
        self.voice_enabled.setChecked(config.get("voice_enabled", True))
        self.wake_enabled = QCheckBox("تفعيل كلمة التنبيه")
        self.wake_enabled.setChecked(config.get("wake_word_enabled", False))
        self.voice_language = QComboBox()
        self.voice_language.addItem("العربية", "ar-SA")
        self.voice_language.addItem("English", "en-US")
        voice_language_index = self.voice_language.findData(config.get("voice_language", "ar-SA"))
        self.voice_language.setCurrentIndex(max(0, voice_language_index))
        voice_form = QFormLayout()
        voice_form.addRow("لغة الصوت", self.voice_language)
        voice_layout.addWidget(self.voice_enabled)
        voice_layout.addWidget(self.wake_enabled)
        voice_layout.addLayout(voice_form)
        voice_layout.addStretch(1)
        tabs.addTab(voice_tab, "الصوت")

        privacy_tab = QWidget()
        privacy_layout = QVBoxLayout(privacy_tab)
        self.incognito_enabled = QCheckBox("بدء الجلسات في الوضع الخفي")
        self.incognito_enabled.setChecked(config.get("incognito", False))
        self.gaming_enabled = QCheckBox("وضع الألعاب")
        self.gaming_enabled.setChecked(config.get("gaming_mode", False))
        privacy_layout.addWidget(self.incognito_enabled)
        privacy_layout.addWidget(self.gaming_enabled)
        privacy_layout.addWidget(QLabel("المفاتيح مخزنة في مخزن Windows ولا تُحفظ في نص الإعدادات."))
        privacy_layout.addStretch(1)
        tabs.addTab(privacy_tab, "الخصوصية")

        screen_tab = QWidget()
        screen_layout = QVBoxLayout(screen_tab)
        self.proactive_enabled = QCheckBox("تفعيل الاقتراحات الاستباقية")
        self.proactive_enabled.setChecked(config.get("proactive_enabled", False))
        self.proactive_interval = QComboBox()
        self.proactive_interval.addItems(["30", "60", "120"])
        self.proactive_interval.setCurrentText(str(config.get("proactive_interval", 60)))
        screen_form = QFormLayout()
        screen_form.addRow("فترة الفحص بالثواني", self.proactive_interval)
        screen_layout.addWidget(self.proactive_enabled)
        screen_layout.addLayout(screen_form)
        screen_layout.addWidget(QLabel("الفحص يُرسل لقطة مؤقتة من الشاشة إلى المزود السحابي بعد موافقتك عند التفعيل، ويُعطّل في وضع الألعاب."))
        screen_layout.addStretch(1)
        tabs.addTab(screen_tab, "الشاشة")

        layout.addWidget(tabs)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self):
        return {
            "provider": self.provider.currentText(),
            "model": self.model.text().strip(),
            "api_key": self.api_key.text(),
            "persona": self.persona.currentText(),
            "voice_enabled": self.voice_enabled.isChecked(),
            "wake_word_enabled": self.wake_enabled.isChecked(),
            "voice_language": self.voice_language.currentData(),
            "incognito": self.incognito_enabled.isChecked(),
            "gaming_mode": self.gaming_enabled.isChecked(),
            "proactive_enabled": self.proactive_enabled.isChecked(),
            "proactive_interval": int(self.proactive_interval.currentText()),
        }


class SilentAskDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("سؤال LUNA الصامت")
        self.setMinimumWidth(460)
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.mode = QComboBox()
        self.mode.addItems(["عام — General", "الشاشة — Screen", "الوكيل — Agent", "قص منطقة — Region Crop"])
        self.prompt = QTextEdit()
        self.prompt.setPlaceholderText("ما الذي تريد أن أساعدك فيه؟")
        self.prompt.setFixedHeight(90)
        form.addRow("الوضع", self.mode)
        form.addRow("سؤالك", self.prompt)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("ابدأ")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        if paths:
            self.prompt.setPlainText(
                self.prompt.toPlainText().strip()
                + ("\n" if self.prompt.toPlainText().strip() else "")
                + "ملفات مرفقة: "
                + ", ".join(paths)
            )

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
        elif event.key() == Qt.Key.Key_Tab:
            self.mode.setCurrentIndex((self.mode.currentIndex() + 1) % self.mode.count())
            event.accept()
        else:
            super().keyPressEvent(event)


class LoreCanvas(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(220)
        self.nodes = memory_rows()

    def refresh(self):
        self.nodes = memory_rows()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#edf6ff"))
        painter.setPen(QPen(QColor("#87aeda"), 1))
        center = QPoint(self.width() // 2, self.height() // 2)
        painter.drawEllipse(center, 20, 20)
        painter.setPen(QPen(QColor("#17304f")))
        painter.drawText(QRect(center.x() - 38, center.y() - 8, 76, 20), Qt.AlignmentFlag.AlignCenter, "LUNA")
        if not self.nodes:
            painter.setPen(QPen(QColor("#61758c")))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "لا توجد ذكريات للعرض")
            return
        count = len(self.nodes)
        radius = max(70, min(self.width(), self.height()) // 3)
        for index, (_, key, value, _) in enumerate(self.nodes[:12]):
            angle = 2 * math.pi * index / max(1, count)
            x = int(center.x() + radius * math.cos(angle))
            y = int(center.y() + radius * math.sin(angle))
            painter.setPen(QPen(QColor("#75a8df"), 2))
            painter.drawLine(center, QPoint(x, y))
            painter.setBrush(QColor("#ffffff"))
            painter.drawEllipse(x - 11, y - 11, 22, 22)
            painter.setPen(QPen(QColor("#17304f")))
            label = key[:18] + ("…" if len(key) > 18 else "")
            painter.drawText(QRect(x - 70, y + 14, 140, 28), Qt.AlignmentFlag.AlignCenter, label)


class MemoryPanel(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        search_layout = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("البحث في الذكريات")
        self.search.textChanged.connect(self.refresh)
        search_layout.addWidget(self.search, 1)
        layout.addLayout(search_layout)
        self.canvas = LoreCanvas()
        layout.addWidget(self.canvas)
        self.items = QListWidget()
        layout.addWidget(self.items, 1)
        buttons = QHBoxLayout()
        add = QPushButton("إضافة")
        edit = QPushButton("تعديل")
        remove = QPushButton("حذف")
        refresh = QPushButton("تحديث")
        for button in (add, edit, remove, refresh):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        add.clicked.connect(self.add_memory)
        edit.clicked.connect(self.edit_memory)
        remove.clicked.connect(self.remove_memory)
        refresh.clicked.connect(self.refresh)
        self.refresh()

    def refresh(self):
        self.items.clear()
        query = self.search.text().strip().lower()
        for memory_id, key, value, created in memory_rows():
            if query and query not in (key + " " + value).lower():
                continue
            item = QListWidgetItem("{} — {}\n{}".format(key, value, created))
            item.setData(Qt.ItemDataRole.UserRole, memory_id)
            self.items.addItem(item)
        self.canvas.refresh()

    def add_memory(self):
        key, accepted = QInputDialog.getText(self, "إضافة ذكرى", "العنوان:")
        if not accepted:
            return
        value, accepted = QInputDialog.getMultiLineText(self, "إضافة ذكرى", "المحتوى:")
        if not accepted:
            return
        try:
            save_memory(key, value)
            self.refresh()
        except Exception as exc:
            QMessageBox.warning(self, "تعذر الحفظ", str(exc))

    def edit_memory(self):
        item = self.items.currentItem()
        if item is None:
            return
        memory_id = item.data(Qt.ItemDataRole.UserRole)
        row = next((r for r in memory_rows() if r[0] == memory_id), None)
        if row is None:
            QMessageBox.warning(self, "تعذر التعديل", "لم تعد الذكرى موجودة.")
            self.refresh()
            return
        key, accepted = QInputDialog.getText(self, "تعديل ذكرى", "العنوان:", text=row[1])
        if not accepted:
            return
        value, accepted = QInputDialog.getMultiLineText(self, "تعديل ذكرى", "المحتوى:", row[2])
        if accepted:
            try:
                save_memory(key, value, memory_id)
                self.refresh()
            except Exception as exc:
                QMessageBox.warning(self, "تعذر الحفظ", str(exc))

    def remove_memory(self):
        item = self.items.currentItem()
        if item is None:
            return
        choice = QMessageBox.question(self, "حذف ذكرى", "هل تريد حذف الذكرى المحددة؟")
        if choice == QMessageBox.StandardButton.Yes:
            delete_memory(item.data(Qt.ItemDataRole.UserRole))
            self.refresh()


class GlassCard(QFrame):
    def __init__(self, title="", description="", parent=None):
        super().__init__(parent)
        self.setObjectName("glassCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("cardTitle")
        self.description_label = QLabel(description)
        self.description_label.setObjectName("cardDescription")
        self.description_label.setWordWrap(True)
        layout.addWidget(self.title_label)
        layout.addWidget(self.description_label)


class LunaOrb(QWidget):
    def __init__(self, status_callback=None, parent=None):
        super().__init__(parent)
        self.status_callback = status_callback
        self.setMinimumSize(190, 190)
        self.setMaximumSize(232, 232)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        center = rect.center()
        for inset, alpha, width in ((8, 26, 2), (24, 42, 3), (42, 82, 4)):
            ring = QRect(center.x() - self.width() // 2 + inset,
                         center.y() - self.height() // 2 + inset,
                         self.width() - inset * 2,
                         self.height() - inset * 2)
            color = QColor(FROST_TOKENS["color"]["accent"])
            color.setAlpha(alpha)
            painter.setPen(QPen(color, width))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(ring)
        gradient = QRadialGradient(center, min(self.width(), self.height()) // 2)
        gradient.setColorAt(0, QColor("#FFFFFF"))
        gradient.setColorAt(0.42, QColor("#AEE0FF"))
        gradient.setColorAt(0.72, QColor("#63A9F2"))
        gradient.setColorAt(1, QColor("#2D72C9"))
        painter.setPen(QPen(QColor("#FFFFFF"), 2))
        painter.setBrush(gradient)
        painter.drawEllipse(QRect(center.x() - 50, center.y() - 50, 100, 100))
        painter.setPen(QPen(QColor("#0B1D55"), 1))
        painter.drawText(QRect(center.x() - 45, center.y() - 12, 90, 24),
                         Qt.AlignmentFlag.AlignCenter, "LUNA")


class HomePage(QWidget):
    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window = window
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 10, 32, 8)
        layout.setSpacing(5)
        top_row = QHBoxLayout()
        top_left = QLabel("مرحبًا بك في LUNA")
        top_left.setObjectName("homeDate")
        top_right = QPushButton("عرض الملاحظات")
        top_right.setObjectName("secondaryPill")
        top_right.clicked.connect(lambda: window.tabs.setCurrentIndex(1))
        top_row.addWidget(top_left)
        top_row.addStretch(1)
        top_row.addWidget(top_right)
        layout.addLayout(top_row)

        title = QLabel("أهلًا بعودتك!")
        title.setObjectName("heroTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel("مساعدك جاهز متى احتجته")
        subtitle.setObjectName("heroSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        orb_row = QHBoxLayout()
        orb_row.addStretch(1)
        orb_row.addWidget(LunaOrb(), 0, Qt.AlignmentFlag.AlignCenter)
        orb_row.addStretch(1)
        layout.addLayout(orb_row)
        cta = QPushButton("↗ ابدأ المحادثة")
        cta.setObjectName("heroCta")
        cta.setFixedSize(276, 55)
        cta.clicked.connect(self.start_chat)
        cta_row = QHBoxLayout()
        cta_row.addStretch(1)
        cta_row.addWidget(cta)
        cta_row.addStretch(1)
        layout.addLayout(cta_row)

        cards = QHBoxLayout()
        cards.setSpacing(18)
        voice_card = GlassCard("الصوت", "الميكروفون وخدمة تحويل الكلام")
        voice_card.layout().addWidget(QLabel("متاح" if sr is not None and sd is not None else "غير متاح"))
        voice_settings = QPushButton("فتح الإعدادات")
        voice_settings.clicked.connect(window.open_settings)
        voice_card.layout().addWidget(voice_settings)
        memory_card = GlassCard("الذاكرة", "حقائق محفوظة على هذا الجهاز")
        memory_card.layout().addWidget(QLabel("{} ذكرى".format(len(memory_rows()))))
        privacy_card = GlassCard("الخصوصية", "حالة جلسة LUNA الحالية")
        privacy_card.layout().addWidget(QLabel("خفي" if window.config.get("incognito") else "عادي"))
        memory_card.layout().itemAt(memory_card.layout().count() - 1).widget().setObjectName("statusValue")
        privacy_card.layout().itemAt(privacy_card.layout().count() - 1).widget().setObjectName("statusValue")
        cards.addWidget(voice_card)
        cards.addWidget(memory_card)
        cards.addWidget(privacy_card)
        layout.addLayout(cards)
        layout.addStretch(1)

    def start_chat(self):
        self.window.tabs.setCurrentIndex(2)
        self.window.input.setFocus()


class WorkspacePage(QWidget):
    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window = window
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(16)
        main_panel = QFrame()
        main_panel.setObjectName("workspacePanel")
        main_layout = QVBoxLayout(main_panel)
        main_layout.setContentsMargins(32, 28, 32, 28)
        main_layout.setSpacing(16)
        title = QLabel("مساحة العمل")
        title.setObjectName("pageTitle")
        main_layout.addWidget(title)

        timeline = GlassCard("اليوم", "ملخص الحالة المحلية")
        timeline.layout().addWidget(QLabel("{} محادثة محفوظة • {} ذكرى محفوظة".format(chat_count(), len(memory_rows()))))
        main_layout.addWidget(timeline)

        up_next = GlassCard("التالي", "لا يوجد مهام محفوظة حاليًا")
        open_chat = QPushButton("بدء محادثة")
        open_chat.clicked.connect(lambda: self.window.tabs.setCurrentIndex(2))
        up_next.layout().addWidget(open_chat)
        main_layout.addWidget(up_next)

        action_row = QHBoxLayout()
        for name, handler in (
            ("المحادثة", lambda: self.window.tabs.setCurrentIndex(2)),
            ("الذاكرة", lambda: self.window.tabs.setCurrentIndex(3)),
            ("تسجيل صوتي", self.window.start_voice_capture),
            ("سؤال صامت", self.window.open_silent_ask),
        ):
            button = QPushButton(name)
            button.clicked.connect(handler)
            action_row.addWidget(button)
        main_layout.addLayout(action_row)
        main_layout.addStretch(1)

        side_panel = QFrame()
        side_panel.setObjectName("workspaceSide")
        side_layout = QVBoxLayout(side_panel)
        side_layout.setContentsMargins(20, 24, 20, 24)
        side_layout.setSpacing(10)
        side_layout.addWidget(QLabel("الوضع الحالي"))
        state = QLabel("الخصوصية: {}\nالوكيل: جاهز\nالاستباقي: {}".format(
            "خفي" if window.config.get("incognito") else "عادي",
            "مفعّل" if window.config.get("proactive_enabled") else "متوقف",
        ))
        state.setWordWrap(True)
        side_layout.addWidget(state)
        side_layout.addStretch(1)
        outer.addWidget(main_panel, 3)
        outer.addWidget(side_panel, 1)


class LunaWindow(QWidget):
    hotkey_wake = Signal()
    hotkey_silent = Signal()
    hotkey_incognito = Signal()
    hotkey_hover = Signal()

    def __init__(self, app):
        super().__init__()
        self.app = app
        font = QFont("Segoe UI")
        font.setPointSize(10)
        app.setFont(font)
        app.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.config = load_config()
        init_db()
        self.workers = set()
        self.voice_listener = None
        self.wake_stop = threading.Event()
        self.proactive_running = False
        self.recognizer = sr.Recognizer() if sr else None
        self.region_selector = None
        self.setWindowTitle("LUNA — مساعدك الذكي")
        self.setObjectName("lunaWindow")
        self.setMinimumSize(820, 650)
        self.resize(960, 760)
        self.setWindowOpacity(0.97)
        self.signals = WorkSignals()
        self.edge_glow = EdgeGlow()
        self.signals.completed.connect(self.on_completed)
        self.signals.failed.connect(self.on_failed)
        self.signals.status.connect(self.set_status)
        self.signals.tool_confirmation.connect(self.confirm_tool)
        self.signals.wake.connect(self.on_wake_text)
        self.hotkey_wake.connect(self.start_voice_capture)
        self.hotkey_silent.connect(self.open_silent_ask)
        self.hotkey_incognito.connect(self.toggle_incognito)
        self.hotkey_hover.connect(self.hover_to_ask)
        self._build_ui()
        self.apply_theme()
        self.apply_config_to_controls()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.perform_proactive_check)
        self.update_proactive_timer()
        if not TEST_MODE:
            self.install_hotkeys()
            if self.config.get("wake_word_enabled"):
                self.start_wake_listener()

    def _build_ui(self):
        self.attachments = []
        self.last_user_prompt = ""
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        nav = QFrame()
        nav.setObjectName("navRail")
        nav.setFixedWidth(68)
        nav_layout = QVBoxLayout(nav)
        nav_layout.setContentsMargins(8, 58, 8, 8)
        nav_layout.setSpacing(10)

        self.nav_home = QPushButton("الرئيسية")
        self.nav_workspace = QPushButton("مساحة العمل")
        self.nav_chat = QPushButton("المحادثة")
        self.nav_memory = QPushButton("الذاكرة")
        self.nav_settings = QPushButton("الإعدادات")
        for button in (self.nav_home, self.nav_workspace, self.nav_chat, self.nav_memory, self.nav_settings):
            button.setObjectName("navButton")
            button.setMinimumHeight(58)
            button.setMaximumHeight(58)
            nav_layout.addWidget(button)
        self.nav_home.clicked.connect(lambda: self.tabs.setCurrentIndex(0))
        self.nav_workspace.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        self.nav_chat.clicked.connect(lambda: self.tabs.setCurrentIndex(2))
        self.nav_memory.clicked.connect(lambda: self.tabs.setCurrentIndex(3))
        self.nav_settings.clicked.connect(self.open_settings)
        nav_layout.addStretch(1)
        self.theme_box = QComboBox()
        self.theme_box.addItems(THEMES.keys())
        self.theme_box.currentTextChanged.connect(self.change_theme)
        nav_layout.addWidget(self.theme_box)

        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        self.header = QFrame()
        self.header.setObjectName("header")
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(18, 4, 18, 4)
        header_layout.setSpacing(12)
        self.header.setFixedHeight(52)
        self.status_label = QLabel("جاهز")
        self.status_label.setObjectName("status")
        self.island = QLabel("LUNA")
        self.island.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.island.setMinimumWidth(260)
        self.island.setObjectName("island")
        header_layout.addWidget(self.status_label)
        header_layout.addStretch(1)
        header_layout.addWidget(self.island)
        header_layout.addStretch(1)
        self.focus_button = QPushButton("تركيز")
        self.focus_button.setToolTip("تبسيط الواجهة وإخفاء التشتيت")
        self.focus_button.clicked.connect(self.toggle_focus)
        self.voice_mic_button = QPushButton("التحدث")
        self.voice_mic_button.clicked.connect(self.start_voice_capture)
        header_layout.addWidget(self.focus_button)
        header_layout.addWidget(self.voice_mic_button)
        main.addWidget(self.header)

        self.tabs = QTabWidget()
        self.tabs.tabBar().hide()
        self.chat_tab = QWidget()
        chat_layout = QVBoxLayout(self.chat_tab)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(8)
        self.chat_view = QTextBrowser()
        self.chat_view.setOpenExternalLinks(True)
        self.chat_view.setPlaceholderText("ابدأ محادثة مع LUNA.")
        chat_layout.addWidget(self.chat_view, 1)

        composer = QFrame()
        composer.setObjectName("composer")
        composer_layout = QVBoxLayout(composer)
        composer_layout.setContentsMargins(10, 8, 10, 8)
        composer_layout.setSpacing(8)
        self.input = QTextEdit()
        self.input.setPlaceholderText("اسأل LUNA...")
        self.input.setFixedHeight(72)
        self.input.installEventFilter(self)
        composer_layout.addWidget(self.input)
        controls = QHBoxLayout()
        controls.setSpacing(6)
        self.mode_box = QComboBox()
        self.mode_box.addItems(["محادثة", "وكيل سطح المكتب"])
        self.web_checkbox = QCheckBox("بحث حي")
        self.voice_checkbox = QCheckBox("رد صوتي")
        self.voice_checkbox.setChecked(True)
        self.voice_checkbox.toggled.connect(self.set_voice_enabled)
        self.attach_button = QPushButton("إرفاق")
        self.attach_button.clicked.connect(self.attach_file)
        self.silent_button = QPushButton("Silent Ask")
        self.silent_button.clicked.connect(self.open_silent_ask)
        self.copy_button = QPushButton("نسخ آخر رد")
        self.copy_button.clicked.connect(self.copy_last_answer)
        self.regenerate_button = QPushButton("إعادة المحاولة")
        self.regenerate_button.clicked.connect(self.regenerate_last)
        self.send_button = QPushButton("إرسال")
        self.send_button.setObjectName("primary")
        self.send_button.clicked.connect(self.send_message)
        for widget in (self.mode_box, self.web_checkbox, self.voice_checkbox, self.attach_button,
                       self.silent_button, self.copy_button, self.regenerate_button, self.send_button):
            controls.addWidget(widget)
        controls.addStretch(1)
        composer_layout.addLayout(controls)
        chat_layout.addWidget(composer)
        self.tabs.addTab(HomePage(self), "الرئيسية")
        self.tabs.addTab(WorkspacePage(self), "مساحة العمل")
        self.tabs.addTab(self.chat_tab, "المحادثة")

        self.memory_panel = MemoryPanel()
        self.memory_tab_index = self.tabs.addTab(self.memory_panel, "الذاكرة")
        main.addWidget(self.tabs, 1)

        bottom = QFrame()
        bottom.setObjectName("statusDock")
        bottom_layout = QHBoxLayout(bottom)
        bottom_layout.setContentsMargins(12, 6, 12, 6)
        self.incognito_button = QPushButton("خصوصية")
        self.incognito_button.setCheckable(True)
        self.incognito_button.clicked.connect(self.toggle_incognito)
        self.gaming_button = QPushButton("ألعاب")
        self.gaming_button.setCheckable(True)
        self.gaming_button.clicked.connect(self.toggle_gaming)
        self.wake_button = QPushButton("تنبيه")
        self.wake_button.setCheckable(True)
        self.wake_button.clicked.connect(self.toggle_wake_word)
        self.proactive_check = QCheckBox("استباقي")
        self.proactive_check.toggled.connect(self.toggle_proactive)
        self.clear_chat_button = QPushButton("مسح المحادثات")
        self.clear_chat_button.clicked.connect(self.clear_chat_history)
        self.interval_box = QComboBox()
        self.interval_box.addItems(["30", "60", "120"])
        self.interval_box.setCurrentText(str(self.config.get("proactive_interval", 60)))
        self.interval_box.currentTextChanged.connect(self.change_proactive_interval)
        self.suggestion = QLabel("Ctrl+N صوت  •  Alt+Shift+S سؤال صامت  •  Ctrl+Shift+P خصوصية")
        self.suggestion.setWordWrap(True)
        for widget in (self.incognito_button, self.gaming_button, self.wake_button,
                       self.proactive_check, self.interval_box, self.clear_chat_button, self.suggestion):
            bottom_layout.addWidget(widget)
        bottom_layout.addStretch(1)
        bottom.setMaximumHeight(42)
        main.addWidget(bottom)
        root_layout = QWidget()
        root_layout.setLayout(main)
        root.addWidget(root_layout, 1)
        self.input.setFocus()

    def eventFilter(self, watched, event):
        if watched is self.input and event.type() == QEvent.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.send_message()
                return True
        return super().eventFilter(watched, event)

    def apply_theme(self):
        theme = THEMES[self.config["theme"]]
        self.setStyleSheet("""
            QWidget {{ background: transparent; color: {text}; font-family: "Segoe UI", "Tahoma", "Arial"; font-size: 13px; }}
            QWidget#lunaWindow {{ background: transparent; border-radius: 28px; }}
            QFrame#navRail {{ background: {glass_card}; border: 1px solid {border}; border-radius: 24px; }}
            QLabel#brand {{ color: {accent}; font-size: 15px; font-weight: 800; padding: 10px 4px; }}
            QPushButton#navButton {{ border: 1px solid transparent; border-radius: 18px; background: transparent; text-align: center; min-width: 52px; }}
            QPushButton#navButton:hover {{ background: {glass_input}; border: 1px solid {border}; }}
            QFrame#header {{ background: {glass_card}; border: 1px solid {border}; border-radius: 20px; }}
            QLabel#island {{ background: {glass_input}; border: 1px solid {border}; border-radius: 18px; padding: 8px 18px; font-weight: 750; }}
            QLabel#status {{ color: {accent}; font-weight: 750; padding-left: 6px; }}
            QTabWidget::pane {{ border: 0; }}
            QTextBrowser, QListWidget {{ background: {glass_card}; border: 1px solid {border}; border-radius: 20px; padding: 10px; }}
            QFrame#composer {{ background: {glass_floating}; border: 1px solid {border}; border-radius: 18px; }}
            QTextEdit {{ background: {glass_input}; border: 1px solid {border}; border-radius: 12px; padding: 8px; }}
