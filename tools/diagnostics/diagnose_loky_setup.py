# -*- coding: utf-8 -*-
"""فحص إعداد مزودي LUNA دون عرض مفاتيح الوصول."""
from __future__ import annotations
import json
import os
import socket
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = [ROOT / ".env", ROOT / ".env.txt", Path.cwd() / ".env", Path.cwd() / ".env.txt"]
ENV_PATH = next((p for p in CANDIDATES if p.is_file()), None)
values = dotenv_values(ENV_PATH, encoding="utf-8-sig") if ENV_PATH else {}
print("LUNA diagnostics — no API key values will be displayed")
print("Project folder:", ROOT)
print("Environment file:", ENV_PATH if ENV_PATH else "NOT FOUND")
for key in ("GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY"):
    present = bool(os.getenv(key, "").strip() or str(values.get(key) or "").strip())
    print(f"{key}:", "FOUND" if present else "MISSING")
try:
    choice = json.loads((ROOT / "provider_selection.json").read_text(encoding="utf-8"))
except Exception:
    choice = {}
print("Selected chat provider:", choice.get("provider", "not configured"))
print("Selected model:", choice.get("model", "default"))
for host in ("generativelanguage.googleapis.com", "api.openai.com"):
    try:
        socket.create_connection((host, 443), timeout=4).close()
        print(f"Network {host}:", "REACHABLE")
    except Exception as exc:
        print(f"Network {host}:", f"UNREACHABLE ({type(exc).__name__})")
print("If a key is MISSING, check that .env is beside main.py and that its variable name is exact.")
