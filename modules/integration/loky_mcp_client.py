"""Catalog feature: LOKY-158 (LOKY Universal MCP Ecosystem).

جسر عميل MCP عبر الـ SDK الرسمي (MIT) باعتمادية اختيارية وتحميل مؤجل،
مع تحقق أمني صارم للإعدادات قبل أي اتصال — نفس فلسفة بوابة الأمان:
- النقل المسموح: stdio بتنفيذي من قائمة مسموحة، أو HTTP على loopback فقط.
- رفض الأسرار: أي مفتاح/توكن في الإعداد يُرفض قبل الاتصال.
- بلا الحزمة: حالة unavailable_needs_setup صادقة — لا اتصال وهمي.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

FEATURE_ID = "LOKY-158"
FEATURE_NAME = "جسر MCP الموحد"

ALLOWED_STDIO_EXECUTABLES = {"python", "pythonw", "py", "node", "npx", "uvx", "uv"}
ALLOWED_TRANSPORTS = {"stdio", "http", "streamable-http"}
LOOPBACK_HOSTS = {"127.0.0.1", "localhost"}

SECRET_PATTERNS = (
    re.compile(r"(?i)api[_-]?key\s*="),
    re.compile(r"(?i)token\s*="),
    re.compile(r"(?i)password\s*="),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
)

SETUP_GUIDE = [
    "1) python -m pip install -r requirements-optional.txt (قسم MCP: mcp — SDK الرسمي).",
    "2) أضف خوادم MCP المحلية إلى إعدادات الإضافات؛ الاتصال السحابي غير مسموح في هذه المرحلة.",
]


def _has_secret(text: str) -> bool:
    return any(p.search(text or "") for p in SECRET_PATTERNS)


def validate_server_config(entry) -> dict:
    """تحقق أمني من إعداد خادم MCP — يعيد حالة مقبول أو مرفوض بسبب واضح."""
    if not isinstance(entry, dict):
        return {"status": "rejected", "reason": "config_not_a_dict"}
    name = str(entry.get("name", "")).strip()
    if not name or " " in name:
        return {"status": "rejected", "reason": "invalid_name"}
    transport = str(entry.get("transport", "stdio")).strip().lower()
    if transport not in ALLOWED_TRANSPORTS:
        return {"status": "rejected", "reason": "transport_not_allowed"}

    if _has_secret(str(entry.get("env", ""))) or _has_secret(str(entry.get("args", ""))):
        return {"status": "rejected", "reason": "secret_pattern_blocked"}

    if transport == "stdio":
        command = entry.get("command") or []
        argv = [str(a) for a in command]
        if not argv or argv[0].lower() not in ALLOWED_STDIO_EXECUTABLES:
            return {"status": "rejected", "reason": "executable_not_allowed"}
        return {"status": "ok", "config": {"name": name, "transport": transport, "command": argv}}

    url = str(entry.get("url", "")).strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in LOOPBACK_HOSTS:
        return {"status": "rejected", "reason": "non_loopback_url_blocked"}
    return {"status": "ok", "config": {"name": name, "transport": transport, "url": url}}


def plan_connections(configs: list) -> dict:
    """خطة اتصالات قابلة للمراجعة: مقبول/مرفوض لكل خادم — لا اتصال هنا."""
    results = []
    for entry in (configs or []):
        results.append(validate_server_config(entry))
    return {
        "status": "ok",
        "feature": FEATURE_ID,
        "servers": results,
        "accepted": sum(1 for r in results if r["status"] == "ok"),
        "rejected": sum(1 for r in results if r["status"] == "rejected"),
    }


def _load_mcp():
    try:
        import mcp  # type: ignore
        return mcp
    except Exception:
        return None


def deps_available(mcp_loader=None) -> dict:
    loader = mcp_loader or _load_mcp
    try:
        return {"mcp": loader() is not None}
    except Exception:
        return {"mcp": False}


class McpBridge:
    """جسر رقيق فوق جلسة MCP — الجلسة نفسها تُبنى خارجيًا وتُحقن هنا."""

    def __init__(self, session=None, mcp_module=None):
        self.session = session
        self.mcp = mcp_module if mcp_module is not None else _load_mcp()

    def available(self) -> bool:
        return self.mcp is not None

    def list_tools(self, session=None) -> dict:
        session = session or self.session
        if self.mcp is None or session is None:
            return {
                "status": "unavailable_needs_setup",
                "feature": FEATURE_ID,
                "setup": SETUP_GUIDE,
            }
        try:
            tools = session.list_tools()
        except Exception as exc:  # noqa: BLE001
            return {"status": "error_bridge_failed", "error": str(exc), "tools": []}
        return {"status": "ok", "feature": FEATURE_ID, "tools": list(tools or [])}


__all__ = [
    "ALLOWED_STDIO_EXECUTABLES",
    "ALLOWED_TRANSPORTS",
    "FEATURE_ID",
    "FEATURE_NAME",
    "LOOPBACK_HOSTS",
    "McpBridge",
    "SETUP_GUIDE",
    "deps_available",
    "plan_connections",
    "validate_server_config",
]
