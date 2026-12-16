# -*- coding: utf-8 -*-
"""Unified VEIO Apps, OAuth sign-in and model marketplace.

The page reuses ExtensionManager, IntegrationHub, the existing MCP OAuth client,
and the Agent Skills/Plugin center. Opening the page performs no network calls.
"""
from __future__ import annotations

import os
from typing import Any, Callable

from modules.ui.i18n import active_language, translate_block
from modules.integration.connection_policy import ConnectionScopePolicy, ScopeDecision, normalize_scopes

from PySide6.QtCore import QThread, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

_ACTIVE_APP_WORKERS: set[Any] = set()


def _tr(value):
    return translate_block(value, active_language())

GOOGLE_CLIENT_ID_ENV = "VEIO_GOOGLE_OAUTH_CLIENT_ID"
GOOGLE_CLIENT_SECRET_ENV = "VEIO_GOOGLE_OAUTH_CLIENT_SECRET"
SLACK_CLIENT_ID_ENV = "VEIO_SLACK_OAUTH_CLIENT_ID"
SLACK_CLIENT_SECRET_ENV = "VEIO_SLACK_OAUTH_CLIENT_SECRET"
OAUTH_CALLBACK_URI = "http://127.0.0.1:8765/oauth/callback"

APP_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "id": "linear",
        "name": "Linear",
        "letter": "L",
        "category": "work",
        "description": "اربط المشروعات والمهام والقضايا، مع بدء الاتصال بخادم القراءة فقط.",
        "kind": "oauth",
        "mcp_name": "linear",
        "endpoint": "https://mcp.linear.app/mcp/readonly",
        "oauth_scope": "",
        "client_id_env": "",
        "client_secret_env": "",
        "oauth_method": "none",
        "access": "قراءة فقط من خلال نقطة /readonly. أي عمليات كتابة غير متاحة عبر هذا الاتصال.",
        "requirements": "تسجيل دخول Linear عبر OAuth 2.1 وDynamic Client Registration. نقطة القراءة فقط هي /mcp/readonly؛ يمكن اختيار فرق محددة أثناء الموافقة.",
        "source": "https://linear.app/docs/mcp",
        "status": "ready",
    },
    {
        "id": "atlassian",
        "name": "Atlassian Rovo",
        "letter": "A",
        "category": "work",
        "description": "Jira وConfluence وBitbucket والبحث في Teamwork Graph من موصل واحد.",
        "kind": "oauth",
        "mcp_name": "atlassian_rovo",
        "endpoint": "https://mcp.atlassian.com/v2/mcp",
        "oauth_scope": "",
        "client_id_env": "",
        "client_secret_env": "",
        "oauth_method": "none",
        "access": "يستخدم صلاحيات حساب Atlassian وموافقات الموقع. الأدوات قد تقرأ أو تنشئ أو تحدث؛ وافق على كل فعل عند استخدامه.",
        "requirements": "OAuth 2.1. قد يتطلب حساب Atlassian Cloud وصلاحيات موقعك.",
        "source": "https://developer.atlassian.com/cloud/rovo-mcp/",
        "status": "ready",
    },
    {
        "id": "google_gmail",
        "name": "Google Gmail",
        "letter": "G",
        "category": "communication",
        "description": "البريد والبحث عن الرسائل عبر خادم Google Workspace الرسمي.",
        "kind": "oauth_static",
        "mcp_name": "google_gmail",
        "endpoint": "https://gmailmcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/gmail.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "قراءة الرسائل فقط باستخدام Gmail readonly scope. لا يرسل أو يحذف بريدًا.",
        "requirements": "أنشئ OAuth Client من نوع Desktop app لاستخدام loopback المحلي، وفعّل Use this client for an AI-powered agent. تُستخدم بيانات العميل نفسها لخدمات Workspace؛ راجع النطاقات المطلوبة وقيود Google Workspace قبل الموافقة.",
        "source": "https://developers.google.com/workspace/guides/configure-mcp-servers",
        "status": "ready",
    },
    {
        "id": "google_drive",
        "name": "Google Drive",
        "letter": "D",
        "category": "files",
        "description": "البحث في الملفات والمجلدات وقراءة محتوى Drive.",
        "kind": "oauth_static",
        "mcp_name": "google_drive",
        "endpoint": "https://drivemcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/drive.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "نطاق Drive للقراءة فقط. لا ينشئ أو يغير أو يحذف الملفات.",
        "requirements": "يستخدم نفس Google OAuth Client الذي أعددته لباقي خدمات Workspace.",
        "source": "https://developers.google.com/workspace/guides/configure-mcp-servers",
        "status": "ready",
    },
    {
        "id": "google_calendar",
        "name": "Google Calendar",
        "letter": "C",
        "category": "productivity",
        "description": "الأحداث والمواعيد والتقويم الأساسي.",
        "kind": "oauth_static",
        "mcp_name": "google_calendar_mcp",
        "endpoint": "https://calendarmcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/calendar.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "قراءة التقويم فقط. لا ينشئ أو يعدل أو يحذف مواعيد.",
        "requirements": "يستخدم نفس Google OAuth Client. خادم Calendar MCP منفصل عن تكامل Calendar القديم.",
        "source": "https://developers.google.com/workspace/guides/configure-mcp-servers",
        "status": "ready",
    },
    {
        "id": "google_docs",
        "name": "Google Docs",
        "letter": "D",
        "category": "files",
        "description": "البحث وقراءة المستندات باستخدام خادم Docs MCP الرسمي.",
        "kind": "oauth_static",
        "mcp_name": "google_docs",
        "endpoint": "https://docsmcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/documents.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "نطاق Documents للقراءة فقط.",
        "requirements": "يستخدم نفس Google OAuth Client لباقي خدمات Workspace.",
        "source": "https://developers.google.com/workspace/docs/api/guides/configure-mcp-server",
        "status": "ready",
    },
    {
        "id": "google_sheets",
        "name": "Google Sheets",
        "letter": "S",
        "category": "files",
        "description": "قراءة جداول Sheets وبياناتها.",
        "kind": "oauth_static",
        "mcp_name": "google_sheets",
        "endpoint": "https://sheetsmcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/spreadsheets.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "نطاق Spreadsheets للقراءة فقط.",
        "requirements": "يستخدم نفس Google OAuth Client لباقي خدمات Workspace.",
        "source": "https://developers.google.com/workspace/guides/configure-mcp-servers",
        "status": "ready",
    },
    {
        "id": "google_tasks",
        "name": "Google Tasks",
        "letter": "T",
        "category": "productivity",
        "description": "قوائم المهام والمهام المرتبطة بحساب Google.",
        "kind": "oauth_static",
        "mcp_name": "google_tasks",
        "endpoint": "https://tasksmcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/tasks.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "نطاق Tasks للقراءة فقط.",
        "requirements": "يستخدم نفس Google OAuth Client لباقي خدمات Workspace.",
        "source": "https://developers.google.com/workspace/guides/configure-mcp-servers",
        "status": "ready",
    },
    {
        "id": "google_slides",
        "name": "Google Slides",
        "letter": "S",
        "category": "files",
        "description": "البحث وقراءة العروض التقديمية ومحتواها.",
        "kind": "oauth_static",
        "mcp_name": "google_slides",
        "endpoint": "https://slidesmcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/presentations.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "قراءة العروض التقديمية فقط. لا ينشئ أو يغير الشرائح.",
        "requirements": "يستخدم Google OAuth Client نفسه مع تفعيل Slides MCP API وGoogle Slides API.",
        "source": "https://developers.google.com/workspace/slides/api/guides/configure-mcp-server",
        "status": "ready",
    },
    {
        "id": "google_chat",
        "name": "Google Chat",
        "letter": "C",
        "category": "communication",
        "description": "البحث وقراءة المساحات والعضويات والرسائل في Google Chat.",
        "kind": "oauth_static",
        "mcp_name": "google_chat",
        "endpoint": "https://chatmcp.googleapis.com/mcp/v1self",
        "oauth_scope": "https://www.googleapis.com/auth/chat.spaces.readonly https://www.googleapis.com/auth/chat.memberships.readonly https://www.googleapis.com/auth/chat.messages.readonly",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "قراءة المساحات والعضويات والرسائل فقط. لا يرسل رسائل ولا ينشئ مساحات.",
        "requirements": "يستخدم Google OAuth Client نفسه مع تفعيل Google Chat API وChat MCP API. قراءة الرسائل لا تتطلب إعداد Chat App.",
        "source": "https://developers.google.com/workspace/chat/api/guides/configure-mcp-server",
        "status": "ready",
    },
    {
        "id": "google_people",
        "name": "Google People",
        "letter": "P",
        "category": "communication",
        "description": "الوصول إلى جهات الاتصال وبيانات الملف الشخصي التي تسمح بها.",
        "kind": "oauth_static",
        "mcp_name": "google_people",
        "endpoint": "https://people.googleapis.com/mcp/v1",
        "oauth_scope": "https://www.googleapis.com/auth/contacts.readonly https://www.googleapis.com/auth/directory.readonly https://www.googleapis.com/auth/userinfo.profile",
        "client_id_env": GOOGLE_CLIENT_ID_ENV,
        "client_secret_env": GOOGLE_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "قراءة جهات الاتصال والدليل والملف الشخصي فقط.",
        "requirements": "يستخدم Google OAuth Client نفسه مع تفعيل People API وPeople MCP service.",
        "source": "https://developers.google.com/people/v1/configure-mcp-server",
        "status": "ready",
    },
    {
        "id": "slack",
        "name": "Slack",
        "letter": "S",
        "category": "communication",
        "description": "البحث والرسائل والقنوات حسب النطاقات التي توافق عليها.",
        "kind": "oauth_registered",
        "mcp_name": "slack",
        "endpoint": "https://mcp.slack.com/mcp",
        "oauth_scope": "",
        "client_id_env": SLACK_CLIENT_ID_ENV,
        "client_secret_env": SLACK_CLIENT_SECRET_ENV,
        "oauth_method": "client_secret_post",
        "access": "يصل فقط إلى بيانات Workspace التي تمنحها في شاشة Slack consent. مراجعة الصلاحيات مطلوبة.",
        "requirements": "Slack لا يقبل Dynamic Client Registration. أنشئ Slack App مسموحًا له باستخدام MCP (داخليًا أو عبر Marketplace)، وأضف عنوان الرجوع المحلي الظاهر هنا إلى OAuth Redirect URLs، ثم أدخل Client ID/Secret. قد تتطلب صلاحيات مساحة العمل موافقة مسؤول.",
        "source": "https://docs.slack.dev/ai/slack-mcp-server/",
        "status": "needs_registration",
    },


    {
        "id": "asana",
        "name": "Asana",
        "letter": "A",
        "category": "work",
        "description": "اربط المشروعات والمهام والفرق في Asana عبر خادم MCP V2 الرسمي.",
        "kind": "oauth_static",
        "mcp_name": "asana",
        "endpoint": "https://mcp.asana.com/v2/mcp",
        "oauth_scope": "",
        "client_id_env": "VEIO_ASANA_MCP_CLIENT_ID",
        "client_secret_env": "VEIO_ASANA_MCP_CLIENT_SECRET",
        "oauth_method": "client_secret_post",
        "access": "وصول مستخدم إلى الأدوات المتاحة حسب صلاحياته ومساحات العمل التي اختارها. يمكن لبعض الأدوات إنشاء أو تحديث مهام؛ كل استدعاء يظل تحت موافقة VEIO.",
        "requirements": "أنشئ MCP app في Asana Developer Console، وأضف عنوان الرجوع المحلي الظاهر هنا كـRedirect URI، واضبط توزيع التطبيق على مساحة العمل. Asana V2 لا يدعم Dynamic Client Registration ولا scopes مطلوبة؛ VEIO يكتشف resource من Protected Resource Metadata.",
        "source": "https://developers.asana.com/docs/integrating-with-asanas-mcp-server",
        "status": "needs_registration",
    },
    {
        "id": "notion",
        "name": "Notion",
        "letter": "N",
        "category": "productivity",
        "description": "اربط صفحات Notion وقواعد البيانات التي تختار مشاركتها مع VEIO.",
        "kind": "oauth",
        "mcp_name": "notion",
        "endpoint": "https://mcp.notion.com/mcp",
        "oauth_scope": "",
        "client_id_env": "",
        "client_secret_env": "",
        "oauth_method": "none",
        "access": "يمكن للخادم قراءة أو إنشاء أو تعديل محتوى Notion وفق الصفحات وقواعد البيانات التي تختار مشاركتها. عمليات الكتابة تظل خاضعة لموافقات VEIO.",
        "requirements": "يدعم Notion OAuth 2.1 مع Dynamic Client Registration؛ سجّل الدخول ثم اختر المحتوى الذي تسمح بمشاركته.",
        "source": "https://github.com/makenotion/notion-cookbook/blob/main/docs/mcp-client-integration.md",
        "status": "ready",
    },
    {
        "id": "github",
        "name": "GitHub",
        "letter": "GH",
        "category": "development",
        "description": "المستودعات والفروع والملفات والقضايا وطلبات السحب.",
        "kind": "api_key",
        "mcp_name": "",
        "key_env": "GITHUB_TOKEN",
        "provider": "",
        "model": "",
        "access": "تكامل VEIO الحالي للقراءة فقط. لا يكتب أو يدمج PRs من هذا الاتصال.",
        "requirements": "أنشئ Fine-grained token بصلاحيات قراءة فقط: Metadata وContents وIssues وPull requests.",
        "source": "https://github.com/settings/personal-access-tokens/new",
        "status": "ready",
    },
    {
        "id": "figma",
        "name": "Figma",
        "letter": "F",
        "category": "design",
        "description": "ملفات Figma والتصميمات والتعليقات وسياق التصميم.",
        "kind": "restricted",
        "mcp_name": "",
        "endpoint": "https://mcp.figma.com/mcp",
        "access": "يعتمد على صلاحيات حساب Figma والملفات التي تسمح بها. يمكن لخادم Figma القراءة والكتابة إلى اللوحة وفق أدواته.",
        "requirements": "خادم Figma MCP يتطلب أن يكون العميل ضمن قائمة العملاء المعتمدة. VEIO يحتاج موافقة/إدراج من Figma قبل تفعيل تسجيل الدخول المباشر.",
        "source": "https://developers.figma.com/docs/figma-mcp-server/",
        "status": "approval_required",
    },
    {
        "id": "vercel",
        "name": "Vercel",
        "letter": "V",
        "category": "development",
        "description": "المشاريع وعمليات النشر وبيانات حساب Vercel.",
        "kind": "restricted",
        "mcp_name": "",
        "endpoint": "https://mcp.vercel.com",
        "access": "قد يتيح الوصول للمشاريع وعمليات النشر؛ لا يتم تفعيله قبل موافقة العميل.",
        "requirements": "Vercel يقصر الاتصال على تطبيقات عملاء معتمدة؛ يلزم قبول VEIO ضمن العملاء المدعومين قبل تفعيل تسجيل الدخول.",
        "source": "https://vercel.com/docs/agent-resources/vercel-mcp",
        "status": "approval_required",
    },
    {
        "id": "custom_mcp",
        "name": "أي خادم MCP آخر",
        "letter": "+",
        "category": "automation",
        "description": "أضف خادم MCP متوافقًا مع Streamable HTTP واستخدم API Key أو OAuth.",
        "kind": "custom",
        "mcp_name": "",
        "access": "تعتمد الصلاحيات على الخادم؛ ستظهر أدواته بعد الاتصال، وتظل كل الأفعال محكومة ببوابة VEIO.",
        "requirements": "أدخل HTTPS endpoint صالحًا. لا تضف خادمًا لا تعرف مصدره أو صلاحياته.",
        "source": "https://modelcontextprotocol.io/",
        "status": "ready",
    },
)

MODEL_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "id": "astra",
        "name": "GPT-6.3 Astra",
        "letter": "A",
        "provider": "openai",
        "model": "gpt-6.3-astra",
        "key_env": "OPENAI_API_KEY",
        "description": "يعمل GPT-6.3 Astra عبر محول Chat Completions الحالي في VEIO. خصائص Responses المتقدمة مثل فهم الفيديو والاستدلال المستمر والأدوات المستضافة لم تُربط بعد.",
        "status": "ready",
        "source": "https://platform.openai.com/docs/models/gpt-6.3-astra",
    },
    {
        "id": "claude",
        "name": "Claude",
        "letter": "C",
        "provider": "anthropic",
        "model": "claude-opus-5-5",
        "key_env": "ANTHROPIC_API_KEY",
        "description": "Claude Opus 5.5 عبر موصل Messages الموجود في VEIO. يمكن تغيير الموديل إلى Sonnet 5.5 أو Haiku 5.5 من إعدادات Anthropic.",
        "status": "ready",
        "source": "https://docs.anthropic.com/",
    },

    {
        "id": "nvidia",
        "name": "NVIDIA NIM",
        "letter": "N",
        "provider": "nvidia",
        "model": "nvidia/nemotron-3-ultra-550b-a55b",
        "key_env": "NVIDIA_API_KEY",
        "description": "موصل NVIDIA NIM الموجود في VEIO عبر OpenAI-compatible Chat Completions.",
        "status": "ready",
        "source": "https://build.nvidia.com/",
    },
    {
        "id": "mistral",
        "name": "Mistral",
        "letter": "M",
        "provider": "mistral",
        "model": "mistral-small-latest",
        "key_env": "MISTRAL_API_KEY",
        "description": "Mistral Small عبر موصل OpenAI-compatible الموجود في VEIO.",
        "status": "ready",
        "source": "https://console.mistral.ai/",
    },
    {
        "id": "qwen",
        "name": "Qwen",
        "letter": "Q",
        "provider": "qwen",
        "model": "qwen4-max",
        "key_env": "DASHSCOPE_API_KEY",
        "description": "Qwen4 Max عبر DashScope باستخدام موصل OpenAI-compatible.",
        "status": "ready",
        "source": "https://dashscope.console.aliyun.com/",
    },
    {
        "id": "gemini",
        "name": "Gemini",
        "letter": "G",
        "provider": "gemini",
        "model": "gemini-3.8-flash",
        "key_env": "GEMINI_API_KEY",
        "description": "المزود الافتراضي الحالي في VEIO؛ يدعم إدخال الصور وفق سجل قدرات المحول.",
        "status": "ready",
        "source": "https://ai.google.dev/gemini-api/docs",
    },
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "letter": "D",
        "provider": "deepseek",
        "model": "deepseek-flash",
        "key_env": "DEEPSEEK_API_KEY",
        "description": "المحول الموجود في VEIO يدعم المحادثة والأدوات، بحسب سجل المزودين.",
        "status": "ready",
        "source": "https://api-docs.deepseek.com/",
    },
    {
        "id": "groq",
        "name": "Groq",
        "letter": "G",
        "provider": "groq",
        "model": "openai/gpt-oss-20b",
        "key_env": "GROQ_API_KEY",
        "description": "مزود سريع متوافق مع OpenAI يستخدمه VEIO كمسار احتياطي.",
        "status": "ready",
        "source": "https://console.groq.com/docs",
    },
)


class _OperationWorker(QThread):
    finished = Signal(str, bool, object)

    def __init__(self, name: str, operation: Callable[[], Any], parent=None):
        super().__init__(parent)
        self.operation_name = name
        self.operation = operation

    def run(self) -> None:
        try:
            result = self.operation()
            self.finished.emit(self.operation_name, True, result)
        except Exception as exc:
            # Never forward exception messages from remote auth providers; they may contain URLs.
            self.finished.emit(self.operation_name, False, type(exc).__name__)


_CLASSIC_APPS_QSS = """
QWidget#veioAppsCenter { background:#0b1420; color:#e8f3fb; }
QLabel#appsTitle { color:#f4f8fc; font-size:22px; font-weight:700; }
QLabel#appsHint { color:#9eb2c4; font-size:12px; }
QFrame#appTile { background:#132131; border:1px solid #294054; border-radius:16px; }
QFrame#appTile:hover { border-color:#3b91a5; background:#172b3d; }
QLabel#appGlyph { color:#79d9e2; background:#1b3448; border:1px solid #31566a;
                 border-radius:14px; font-size:20px; font-weight:700; }
QLabel#appName { color:#edf6fb; font-size:14px; font-weight:700; }
QLabel#appMeta { color:#8ea7ba; font-size:11px; }
QLabel#appMeta[connected="true"] { color:#65d5b2; }
QLabel#appDescription { color:#b7c6d2; font-size:12px; }
QPushButton#appPlus { color:#06161d; background:#73d4dc; border:0; border-radius:16px;
                     font-size:19px; font-weight:700; min-width:34px; max-width:34px;
                     min-height:34px; max-height:34px; }
QPushButton#appPlus:hover { background:#a0e6ea; }
QPushButton#appSecondary { color:#dceaf2; background:#1a3042; border:1px solid #365267;
                          border-radius:9px; padding:6px 11px; }
QPushButton#appSecondary:disabled { color:#758896; }
QLineEdit#appSearch, QComboBox#appFilter { color:#e8f3fb; background:#101e2c;
    border:1px solid #30495d; border-radius:18px; padding:8px 12px; }
QTabWidget::pane { background:#0e1a27; border:1px solid #263b4e; border-radius:12px; }
QTabBar::tab { color:#aabccb; padding:8px 13px; margin:3px; border-radius:9px; }
QTabBar::tab:selected { color:#fff; background:#1d3b50; border:1px solid #37657a; }
QScrollArea { background:transparent; border:0; }
QDialog { background:#0b1420; color:#e8f3fb; }
QLineEdit#secretInput { color:#edf6fb; background:#101e2c; border:1px solid #355267;
                       border-radius:9px; padding:8px; }
"""


def _is_classic_theme() -> bool:
    try:
        from luna_design import theme_name
        return theme_name() == "mono_dark"
    except Exception:
        return False


def refresh_apps_center_theme(root) -> None:
    """Reapply the correct stylesheet to open app-centre pages after a theme switch."""
    try:
        pages = list(root.findChildren(QWidget, "veioAppsCenter"))
        if getattr(root, "objectName", lambda: "")() == "veioAppsCenter":
            pages.insert(0, root)
        sheet = _CLASSIC_APPS_QSS if _is_classic_theme() else ""
        for page in pages:
            page.setStyleSheet(sheet)
    except Exception:
        pass


def _add_oauth_server(manager, item: dict[str, Any]) -> None:
    existing = {str(row.get("name", "")): row for row in manager.list_mcp_servers()}
    name = str(item["mcp_name"])
    if name in existing:
        row = existing[name]
        if (
            str(row.get("url", "")) != str(item["endpoint"])
            or row.get("oauth_enabled") is not True
            or str(row.get("oauth_client_id_env", "") or "") != str(item.get("client_id_env", "") or "")
            or str(row.get("oauth_client_secret_env", "") or "") != str(item.get("client_secret_env", "") or "")
            or str(row.get("oauth_scope", "") or "") != str(item.get("oauth_scope", "") or "")
            or str(row.get("oauth_auth_method", "none") or "none") != str(item.get("oauth_method", "none") or "none")
        ):
            raise RuntimeError(
                f"يوجد إعداد سابق باسم {name} لكنه لا يطابق موصل VEIO الرسمي. "
                "أزل الإعداد السابق أو غيّر اسمه قبل الربط؛ لم نغيّر أي إعداد موجود."
            )
        return
    manager.add_mcp_server(
        name=name,
        label=str(item["name"]),
        url=str(item["endpoint"]),
        key_env="",
        oauth_enabled=True,
        oauth_client_id_env=str(item.get("client_id_env", "") or ""),
        oauth_client_secret_env=str(item.get("client_secret_env", "") or ""),
        oauth_scope=str(item.get("oauth_scope", "") or ""),
        oauth_auth_method=str(item.get("oauth_method", "none") or "none"),
    )


def _oauth_scope_provider(item: dict[str, Any]) -> str:
    """Map a known app card to its exact reviewed OAuth scope namespace."""
    explicit = item.get("scope_provider")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip().lower()
    app_id = str(item.get("id", "") or "").strip().lower()
    if app_id.startswith("google_"):
        return "google"
    known = {
        "slack": "slack",
        "notion": "notion",
        "github": "github",
        "linear": "linear",
        "atlassian": "atlassian",
    }
    return known.get(app_id, "mcp")


def _assess_oauth_scope_request(
    item: dict[str, Any],
    policy: ConnectionScopePolicy | None = None,
):
    """Assess only declared scopes. Dynamic-provider scopes remain provider-confirmed."""
    raw_scopes = item.get("oauth_scope", "")
    if not isinstance(raw_scopes, str):
        raise ValueError("إعداد نطاقات OAuth غير صالح.")
    scopes = normalize_scopes(raw_scopes)
    if not scopes:
        return None
    evaluator = policy or ConnectionScopePolicy()
    return evaluator.assess(_oauth_scope_provider(item), scopes)


def _card_status(item: dict[str, Any], manager, integration_hub, credential_store) -> tuple[str, bool]:
    kind = item["kind"]
    if kind in {"oauth", "oauth_static", "oauth_registered"}:
        name = str(item["mcp_name"])
        try:
            row = next((x for x in manager.list_mcp_servers() if x.get("name") == name), None)
        except Exception:
            row = None
        if row and not row.get("configured", True):
            return "يحتاج إعداد بيانات OAuth", False
        if row and row.get("oauth_session_saved"):
            return "جلسة دخول محفوظة — غير مختبرة الآن", True
        if row:
            return "مضاف — لم يسجل الدخول", False
        return "غير متصل", False
    if kind == "api_key":
        has = bool(credential_store and credential_store.has_secret(item["key_env"]))
        if not has:
            has = bool(os.environ.get(item["key_env"], "").strip())
        return ("مفتاح محفوظ", True) if has else ("يحتاج مفتاحًا", False)
    if kind == "restricted":
        return "بانتظار موافقة المزوّد", False
    if kind == "custom":
        return "إضافة يدوية", False
    return "غير معروف", False


def open_apps_center(
    parent: QWidget | None,
    *,
    manager,
    integration_hub,
    credential_store,
    model_router,
    on_model_selected: Callable[[str, str], None] | None = None,
    plugin_runtime=None,
    authorize_plugin_execution=None,
    authorize_network: Callable[[str, str], bool] | None = None,
    connection_control_plane=None,
    embedded: bool = True,
) -> QWidget:
    """Render the unified app/model/skills experience; no network call on page open."""
    scope_policy = (
        getattr(connection_control_plane, "scope_policy", None)
        if connection_control_plane is not None else None
    )
    if not isinstance(scope_policy, ConnectionScopePolicy):
        scope_policy = ConnectionScopePolicy()

    page = QWidget(parent)
    page.setObjectName("veioAppsCenter")
    page.setLayoutDirection(Qt.RightToLeft)
    page.setStyleSheet(_CLASSIC_APPS_QSS if _is_classic_theme() else "")
    root = QVBoxLayout(page)
    root.setContentsMargins(12, 12, 12, 12)
    root.setSpacing(10)

    heading_row = QHBoxLayout()
    heading = QLabel("التطبيقات والاتصالات")
    heading.setObjectName("appsTitle")
    heading_row.addWidget(heading)
    heading_row.addStretch(1)
    refresh_button = QPushButton("تحديث الحالة")
    refresh_button.setObjectName("appSecondary")
    heading_row.addWidget(refresh_button)
    root.addLayout(heading_row)

    intro = QLabel(
        "اربط التطبيقات بحسابك من هنا. زر + يفتح صفحة الاتصال أو تسجيل الدخول؛ "
        "لن يتم إرسال بياناتك أو الاتصال بخادم لمجرد فتح هذه الصفحة."
    )
    intro.setObjectName("appsHint")
    intro.setWordWrap(True)
    root.addWidget(intro)

    tabs = QTabWidget()
    tabs.setObjectName("appsCenterTabs")
    root.addWidget(tabs, 1)

    apps_page = QWidget()
    apps_layout = QVBoxLayout(apps_page)
    toolbar = QHBoxLayout()
    search = QLineEdit()
    search.setObjectName("appSearch")
    search.setPlaceholderText("ابحث عن تطبيق: Google، Linear، Slack...")
    category = QComboBox()
    category.setObjectName("appFilter")
    for label, value in (
        ("كل التطبيقات", "all"),
        ("العمل والمشروعات", "work"),
        ("البريد والتواصل", "communication"),
        ("الملفات والمستندات", "files"),
        ("الإنتاجية", "productivity"),
        ("التطوير", "development"),
        ("التصميم", "design"),
        ("الأتمتة", "automation"),
    ):
        category.addItem(label, value)
    toolbar.addWidget(search, 1)
    toolbar.addWidget(category)
    apps_layout.addLayout(toolbar)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    host = QWidget()
    grid = QGridLayout(host)
    grid.setContentsMargins(2, 4, 2, 12)
    grid.setHorizontalSpacing(12)
    grid.setVerticalSpacing(12)
    grid.setColumnStretch(0, 1)
    grid.setColumnStretch(1, 1)
    scroll.setWidget(host)
    apps_layout.addWidget(scroll, 1)
    tabs.addTab(apps_page, "التطبيقات")

    models_page = QWidget()
    models_layout = QVBoxLayout(models_page)
    models_info = QLabel(
        "اختر مزودًا للنماذج مثل GPT-6.3 Astra أو Claude. مفاتيح API تُحفظ في مخزن Windows المشفّر، "
        "ولا تظهر بعد حفظها."
    )
    models_info.setObjectName("appsHint")
    models_info.setWordWrap(True)
    models_layout.addWidget(models_info)
    models_grid_host = QWidget()
    models_grid = QGridLayout(models_grid_host)
    models_grid.setContentsMargins(2, 4, 2, 12)
    models_grid.setHorizontalSpacing(12)
    models_grid.setVerticalSpacing(12)
    models_grid.setColumnStretch(0, 1)
    models_grid.setColumnStretch(1, 1)
    models_scroll = QScrollArea()
    models_scroll.setWidgetResizable(True)
    models_scroll.setWidget(models_grid_host)
    models_layout.addWidget(models_scroll, 1)
    tabs.addTab(models_page, "نماذج الذكاء")

    skills_page = QWidget()
    skills_layout = QVBoxLayout(skills_page)
    skills_hint = QLabel("تستعمل VEIO سجل المهارات ومتجر Claude Plugins الموجودين بالفعل. المهارات تعليمات غير موثوقة؛ لا تمنحها صلاحيات ولا تشغّل scripts تلقائيًا.")
    skills_hint.setObjectName("appsHint")
    skills_hint.setWordWrap(True)
    skills_layout.addWidget(skills_hint)
    try:
        from veio_extensions_center import open_extensions_dialog
        skills_store = open_extensions_dialog(
            skills_page,
            manager,
            plugin_runtime,
            authorize_plugin_execution,
            embedded=True,
        )
        skills_layout.addWidget(skills_store, 1)
    except Exception as exc:
        failure = QLabel(f"تعذر تحميل متجر المهارات والإضافات ({type(exc).__name__}).")
        failure.setObjectName("appsHint")
        skills_layout.addWidget(failure, 1)
    tabs.addTab(skills_page, "Skills وPlugins")

    status_chips: dict[str, QLabel] = {}
    app_cards: list[tuple[QFrame, dict[str, Any]]] = []
    model_cards: list[tuple[QFrame, dict[str, Any]]] = []
    workers: set[_OperationWorker] = set()

    def make_card(item: dict[str, Any], status_label: QLabel, action: Callable[[], None]) -> QFrame:
        card = QFrame()
        card.setObjectName("appTile")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        top = QHBoxLayout()
        glyph = QLabel(str(item["letter"]))
        glyph.setObjectName("appGlyph")
        glyph.setFixedSize(46, 46)
        glyph.setAlignment(Qt.AlignCenter)
        top.addWidget(glyph)
        title_stack = QVBoxLayout()
        name = QLabel(str(item["name"]))
        name.setObjectName("appName")
        name.setWordWrap(True)
        status_label.setObjectName("appMeta")
        title_stack.addWidget(name)
        title_stack.addWidget(status_label)
        top.addLayout(title_stack, 1)
        plus = QPushButton("+")
        plus.setObjectName("appPlus")
        plus.setToolTip("إضافة التطبيق أو إدارة اتصاله")
        plus.clicked.connect(lambda _checked=False: action())
        top.addWidget(plus, 0, Qt.AlignTop)
        layout.addLayout(top)
        description = QLabel(str(item["description"]))
        description.setObjectName("appDescription")
        description.setWordWrap(True)
        description.setMinimumHeight(46)
        layout.addWidget(description, 1)
        return card

    def set_status(chip: QLabel, text: str, connected: bool = False) -> None:
        chip.setText(("● " if connected else "○ ") + text)
        chip.setProperty("connected", bool(connected))
        chip.style().unpolish(chip)
        chip.style().polish(chip)

    def show_source(url: str) -> None:
        if url:
            QDesktopServices.openUrl(QUrl(url))

    def run_worker(
        name: str,
        operation: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_failure: Callable[[str], None] | None = None,
    ) -> None:
        worker = _OperationWorker(name, operation, page)
        workers.add(worker)
        _ACTIVE_APP_WORKERS.add(worker)

        def done(operation_name: str, ok: bool, result: Any) -> None:
            workers.discard(worker)
            _ACTIVE_APP_WORKERS.discard(worker)
            if ok:
                on_success(result)
            else:
                if callable(on_failure):
                    on_failure(str(result))
                QMessageBox.warning(
                    page,
                    "تعذر إكمال الاتصال",
                    f"فشلت عملية {operation_name} ({result}). راجع الإعدادات وموافقة الحساب وحالة الخادم.",
                )
            refresh_status()

        worker.finished.connect(done)
        worker.start()

    def existing_server(item: dict[str, Any]) -> dict[str, Any] | None:
        if manager is None or not item.get("mcp_name"):
            return None
        try:
            return next((row for row in manager.list_mcp_servers() if row.get("name") == item["mcp_name"]), None)
        except Exception:
            return None

    def save_static_client_credentials(
        item: dict[str, Any], dialog: QDialog, *, persist: bool = True
    ) -> bool:
        if credential_store is None:
            QMessageBox.warning(dialog, "مخزن المفاتيح غير متاح", "تعذر تهيئة مخزن Windows DPAPI. لم يتم حفظ أي سر.")
            return False
        if not item.get("client_id_env"):
            return True
        client_id = dialog.findChild(QLineEdit, "oauthClientId").text().strip()
        client_secret = dialog.findChild(QLineEdit, "oauthClientSecret").text().strip()
        existing_id = os.environ.get(item["client_id_env"], "").strip()
        existing_secret = (
            os.environ.get(item["client_secret_env"], "").strip()
            if item.get("client_secret_env") else ""
        )
        try:
            has_saved_secret = bool(existing_secret) or (
                bool(item.get("client_secret_env"))
                and credential_store.has_secret(item["client_secret_env"])
            )
        except Exception:
            has_saved_secret = bool(existing_secret)
        if not client_id:
            client_id = existing_id
        existing = existing_server(item)
        if existing and existing.get("oauth_session_saved"):
            proposed_secret = client_secret or existing_secret
            if client_id != existing_id or proposed_secret != existing_secret:
                QMessageBox.warning(
                    dialog,
                    "إزالة الجلسة القديمة أولًا",
                    "هذا التطبيق لديه جلسة OAuth محفوظة. لا يمكن تغيير Client ID/Secret أثناء بقاء الجلسة. "
                    "استخدم «إزالة إعداد التطبيق من VEIO»، ثم أعد إدخال بيانات التطبيق وتسجيل الدخول.",
                )
                return False
        requires_secret = str(item.get("oauth_method", "none")) != "none"
        if not client_id or (requires_secret and not client_secret and not has_saved_secret):
            needed = "Client ID وClient Secret" if requires_secret else "Client ID"
            QMessageBox.information(dialog, "بيانات OAuth مطلوبة", f"أدخل {needed} أول مرة. إذا سبق حفظهما فلا يلزم إدخالهما مجددًا.")
            return False
        if persist:
            try:
                if client_id:
                    credential_store.set_secret(item["client_id_env"], client_id)
                if client_secret:
                    credential_store.set_secret(item["client_secret_env"], client_secret)
            except Exception as exc:
                QMessageBox.critical(dialog, "تعذر حفظ بيانات OAuth", str(exc))
                return False
        return True

    def start_oauth_connection(item: dict[str, Any], dialog: QDialog) -> None:
        if manager is None or integration_hub is None:
            QMessageBox.warning(dialog, "خدمة التكاملات غير متاحة", "تعذر تهيئة مدير التكاملات في هذه النسخة.")
            return
        configured_item = dict(item)
        scope_input = dialog.findChild(QLineEdit, "oauthScopes")
        if scope_input is not None:
            configured_item["oauth_scope"] = scope_input.text().strip()
        existing = existing_server(item)
        if existing and (
            str(existing.get("url", "")) != str(configured_item.get("endpoint", ""))
            or existing.get("oauth_enabled") is not True
            or str(existing.get("oauth_client_id_env", "") or "") != str(configured_item.get("client_id_env", "") or "")
            or str(existing.get("oauth_client_secret_env", "") or "") != str(configured_item.get("client_secret_env", "") or "")
            or str(existing.get("oauth_scope", "") or "") != str(configured_item.get("oauth_scope", "") or "")
            or str(existing.get("oauth_auth_method", "none") or "none") != str(configured_item.get("oauth_method", "none") or "none")
        ):
            QMessageBox.information(
                dialog,
                "إعادة إعداد مطلوبة",
                "إعداد التطبيق المحفوظ يختلف عن العنوان أو نطاقات OAuth الحالية. "
                "أزل إعداد التطبيق من VEIO ثم أعد الربط؛ لم يتم تغيير بيانات الدخول المحفوظة.",
            )
            return
        if configured_item.get("kind") in {"oauth_static", "oauth_registered"}:
            if not save_static_client_credentials(configured_item, dialog, persist=False):
                return
        try:
            scope_assessment = _assess_oauth_scope_request(configured_item, scope_policy)
        except Exception as exc:
            QMessageBox.warning(
                dialog,
                "تعذر فحص صلاحيات OAuth",
                f"لم يبدأ تسجيل الدخول لأن نطاقات الصلاحيات غير صالحة ({type(exc).__name__}).",
            )
            return
        if scope_assessment is not None:
            if scope_assessment.decision is ScopeDecision.DENY:
                blocked = "\n".join(
                    f"• {finding.scope}: {finding.reason}"
                    for finding in scope_assessment.findings
                    if finding.decision == ScopeDecision.DENY.value
                )
                QMessageBox.warning(
                    dialog,
                    "نطاق OAuth مرفوض",
                    "منع VEIO طلب صلاحيات عالية الخطورة أو إدارية. لم يبدأ الاتصال.\n\n" + blocked,
                )
                return
            if scope_assessment.decision is ScopeDecision.REVIEW:
                review_lines = []
                for finding in scope_assessment.findings:
                    review_lines.append(
                        f"• {finding.scope}\n"
                        f"  مستوى الوصول: {finding.access} | الخطورة: {finding.risk}\n"
                        f"  السبب: {finding.reason}"
                    )
                    if finding.suggested_alternative:
                        review_lines.append(
                            f"  بديل أقل صلاحية: {finding.suggested_alternative}"
                        )
                review_answer = QMessageBox.question(
                    dialog,
                    "مراجعة صلاحيات OAuth",
                    "طلب التطبيق نطاقات تحتاج موافقة منفصلة. راجع كل صلاحية قبل المتابعة:\n\n"
                    + "\n".join(review_lines)
                    + "\n\nالموافقة هنا لا تستبدل موافقة VEIO المركزية. هل توافق على متابعة تسجيل الدخول؟",
                    QMessageBox.Yes | QMessageBox.Cancel,
                    QMessageBox.Cancel,
                )
                if review_answer != QMessageBox.Yes:
                    return
        permission_description = f"MCP server {configured_item['mcp_name']}: tools/list"
        answer = QMessageBox.question(
            dialog,
            "السماح باتصال التطبيق",
            _tr(
                "قبل فتح صفحة تسجيل الدخول، سيُجري VEIO اتصال HTTPS بخادم التطبيق "
                "لاكتشاف الأدوات وبدء OAuth 2.1.\n\n"
                f"التطبيق: {configured_item['name']}\n"
                f"الخادم: {configured_item['endpoint']}\n"
                f"الصلاحيات المعلنة: {configured_item['access']}\n\n"
                "بعد تسجيل الدخول، ستظل كل أداة تحتاج موافقة VEIO المركزية عند استخدامها. "
                "هل تسمح ببدء الاتصال؟"
            ),
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        if not callable(authorize_network) or not authorize_network("network", permission_description):
            QMessageBox.warning(
                dialog,
                "الاتصال مرفوض",
                "لم تُمنح موافقة VEIO المركزية. لم يتم بدء الاتصال أو فتح تسجيل الدخول.",
            )
            return
        if configured_item.get("kind") in {"oauth_static", "oauth_registered"}:
            if not save_static_client_credentials(configured_item, dialog, persist=True):
                return
        try:
            _add_oauth_server(manager, configured_item)
        except Exception as exc:
            QMessageBox.critical(dialog, "تعذر إعداد التطبيق", str(exc))
            return
        button = dialog.findChild(QPushButton, "oauthContinue")
        if button:
            button.setEnabled(False)
            button.setText(_tr("جارٍ فتح تسجيل الدخول…"))
        note = dialog.findChild(QLabel, "oauthProgress")
        if note:
            note.setText(_tr("سيُفتح المتصفح لتسجيل الدخول. بعد الموافقة سيعود VEIO إلى التطبيق."))
        run_worker(
            str(configured_item["name"]),
            lambda: manager.connect_mcp_oauth(configured_item["mcp_name"]),
            lambda result: (
                note.setText(_tr(
                    f"تم تسجيل الدخول. الخادم أعلن {result.get('tool_count', 0)} أداة. "
                    "سيظل كل استخدام للأداة خاضعًا لبوابة موافقات VEIO."
                )) if note else None,
                button.setText(_tr("تم الربط")) if button else None,
            ),
            lambda _error: (
                note.setText(_tr("لم يكتمل تسجيل الدخول. راجع رسالة الخطأ ثم أعد المحاولة.")) if note else None,
                button.setEnabled(True) if button else None,
                button.setText(_tr("إعادة المحاولة")) if button else None,
            ),
        )

    def test_custom_mcp_connection(item: dict[str, Any], dialog: QDialog, state: QLabel) -> None:
        if integration_hub is None or not item.get("mcp_name"):
            QMessageBox.warning(dialog, "التكامل غير متاح", "تعذر تهيئة IntegrationHub لهذا الخادم.")
            return
        name = str(item["mcp_name"])
        answer = QMessageBox.question(
            dialog,
            "السماح باختبار الاتصال",
            _tr(
                f"سيُجري VEIO اتصالًا بخادم MCP لاكتشاف أدواته.\n\n"
                f"الخادم: {name}\n"
                f"العنوان: {item.get('endpoint', '')}\n"
                f"الصلاحيات: {item.get('access', '')}\n\n"
                "سيُجري VEIO عملية اكتشاف أدوات واحدة؛ إذا كانت هذه أول مرة فسيتضمن الطلب تهيئة MCP تلقائيًا. "
                "لن تُنفّذ أي أداة من أدوات الخادم الآن. هل تسمح باختبار الاتصال؟"
            ),
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        if not callable(authorize_network):
            QMessageBox.warning(dialog, "الاتصال مرفوض", "بوابة موافقات VEIO المركزية غير متاحة.")
            return
        # list_tools owns one audited approval. Its first call performs the
        # MCP initialize handshake internally, so requesting a second
        # "initialize" grant here would leave an unused one-shot approval.
        exact_description = f"MCP server {name}: tools/list"
        if not authorize_network("network", exact_description):
            QMessageBox.warning(
                dialog,
                "الاتصال مرفوض",
                "لم تُمنح موافقة VEIO المركزية لاكتشاف الأدوات؛ لم يبدأ الاتصال.",
            )
            return
        state.setText(_tr("جارٍ اكتشاف الأدوات…"))
        run_worker(
            str(item["name"]),
            lambda: integration_hub.test(name),
            lambda result: state.setText(str(result)[:600]),
            lambda _error: state.setText(_tr("فشل الاتصال؛ راجع العنوان ومفتاح API وسجل الخادم.")),
        )

    def remove_app_configuration(item: dict[str, Any], dialog: QDialog) -> None:
        if manager is None or not item.get("mcp_name"):
            return
        answer = QMessageBox.question(
            dialog,
            "إزالة إعداد التطبيق",
            f"إزالة إعداد {item['name']} وجلسة OAuth المحفوظة لهذا الخادم من VEIO؟ "
            "لن يتم حذف حسابك لدى مزود الخدمة. بيانات OAuth المشتركة مثل Google Client ID/Secret ستظل محفوظة لإعادة الاستخدام.",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            manager.remove_mcp_server(item["mcp_name"])
            if str(item.get("id", "")).startswith("custom:"):
                scope_input = dialog.findChild(QLineEdit, "oauthScopes")
                if scope_input is not None:
                    item["oauth_scope"] = scope_input.text().strip()
            if str(item.get("id", "")).startswith("custom:") and credential_store is not None:
                for key_name in (item.get("key_env", ""), item.get("client_id_env", ""), item.get("client_secret_env", "")):
                    if key_name:
                        credential_store.delete_secret(key_name)
            refresh_status()
            filter_apps()
            dialog.accept()
        except Exception as exc:
            QMessageBox.warning(dialog, "تعذر إزالة إعداد التطبيق", str(exc))

    def disconnect_app(item: dict[str, Any], dialog: QDialog) -> None:
        answer = QMessageBox.question(
            dialog,
            "فصل التطبيق",
            f"إزالة جلسة تسجيل الدخول المحفوظة لتطبيق {item['name']} من هذا الجهاز؟",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            manager.disconnect_mcp_oauth(item["mcp_name"])
            QMessageBox.information(dialog, "تم الفصل", "تم حذف رموز OAuth المحفوظة.")
            refresh_status()
        except Exception as exc:
            QMessageBox.warning(dialog, "تعذر فصل التطبيق", str(exc))

    def open_app_details(item: dict[str, Any]) -> None:
        status, connected = _card_status(item, manager, integration_hub, credential_store)
        dialog = QDialog(page)
        dialog.setWindowTitle(_tr("اتصال " + item["name"]))
        dialog.setMinimumWidth(520)
        dialog.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(dialog)
        title = QLabel(item["name"])
        title.setObjectName("appsTitle")
        layout.addWidget(title)
        description = QLabel(item["description"])
        description.setWordWrap(True)
        layout.addWidget(description)
        state = QLabel(status)
        state.setObjectName("appsHint")
        layout.addWidget(state)

        form = QFormLayout()
        form.addRow("نوع الاتصال:", QLabel("OAuth 2.1" if item["kind"].startswith("oauth") else "مفتاح API" if item["kind"] == "api_key" else "موافقة مزوّد"))
        if item.get("endpoint"):
            endpoint_label = QLabel(item["endpoint"])
            endpoint_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            endpoint_label.setWordWrap(True)
            form.addRow("عنوان الخادم:", endpoint_label)
        layout.addLayout(form)

        access = QLabel("الصلاحيات والبيانات: " + item["access"])
        access.setWordWrap(True)
        access.setObjectName("appsHint")
        layout.addWidget(access)
        requirements = QLabel("المتطلبات: " + item["requirements"])
        requirements.setWordWrap(True)
        requirements.setObjectName("appsHint")
        layout.addWidget(requirements)

        if item.get("source"):
            source_row = QHBoxLayout()
            source_button = QPushButton("المصدر الرسمي")
            source_button.setObjectName("appSecondary")
            source_button.clicked.connect(lambda: show_source(item["source"]))
            source_row.addWidget(source_button)
            source_row.addStretch(1)
            layout.addLayout(source_row)

        if item["kind"] in {"oauth", "oauth_static", "oauth_registered"}:
            if item.get("client_id_env"):
                client_id = QLineEdit()
                client_id.setObjectName("oauthClientId")
                client_id.setPlaceholderText("OAuth Client ID")
                client_id.setText(os.environ.get(item["client_id_env"], ""))
                secret = QLineEdit()
                secret.setObjectName("oauthClientSecret")
                secret.setEchoMode(QLineEdit.Password)
                secret.setPlaceholderText("OAuth Client Secret")
                form.addRow("Client ID:", client_id)
                form.addRow("Client Secret:", secret)
                callback = QLabel(_tr("عنوان الرجوع الذي يجب تسجيله في تطبيق المطوّر:\n" + OAUTH_CALLBACK_URI))
                callback.setObjectName("appsHint")
                callback.setTextInteractionFlags(Qt.TextSelectableByMouse)
                callback.setWordWrap(True)
                layout.addWidget(callback)
                if item.get("client_id_env") == GOOGLE_CLIENT_ID_ENV:
                    shared = QLabel(
                        "تُستخدم بيانات Google OAuth نفسها لخدمات Gmail وDrive وCalendar وDocs وSheets وTasks وSlides وChat وPeople. "
                        "تستخدم VEIO نقاط /mcp/v1self المحدودة حيث تتوفر؛ بعض الأدوات التي تحتاج موافقة إضافية لن تظهر لأن عميل MCP الحالي لا يعرض form elicitation."
                    )
                    shared.setObjectName("appsHint")
                    shared.setWordWrap(True)
                    layout.addWidget(shared)
            scope_input = QLineEdit(str(item.get("oauth_scope", "") or ""))
            scope_input.setObjectName("oauthScopes")
            scope_input.setPlaceholderText("نطاقات OAuth — يديرها مزود الخدمة للتطبيقات المدمجة")
            if not str(item.get("id", "")).startswith("custom:"):
                scope_input.setReadOnly(True)
                scope_input.setToolTip("نطاقات موصل VEIO المدمج ثابتة لمنع توسيع الصلاحيات دون قصد.")
            form.addRow("OAuth scopes:", scope_input)
            progress = QLabel("")
            progress.setObjectName("oauthProgress")
            progress.setWordWrap(True)
            layout.addWidget(progress)
            actions = QHBoxLayout()
            connect_button = QPushButton("إعادة الاختبار / تسجيل الدخول" if connected else "تسجيل الدخول")
            connect_button.setObjectName("oauthContinue")
            connect_button.setEnabled(True)
            connect_button.clicked.connect(lambda: start_oauth_connection(item, dialog))
            actions.addWidget(connect_button)
            if connected:
                disconnect_button = QPushButton("فصل الجلسة")
                disconnect_button.setObjectName("appSecondary")
                disconnect_button.clicked.connect(lambda: disconnect_app(item, dialog))
                actions.addWidget(disconnect_button)
            layout.addLayout(actions)
            if existing_server(item) is not None:
                remove_setup_button = QPushButton("إزالة إعداد التطبيق من VEIO")
                remove_setup_button.setObjectName("appSecondary")
                remove_setup_button.clicked.connect(lambda: remove_app_configuration(item, dialog))
                layout.addWidget(remove_setup_button)
        elif item["kind"] == "api_key":
            key_input = QLineEdit()
            key_input.setObjectName("secretInput")
            key_input.setEchoMode(QLineEdit.Password)
            key_input.setPlaceholderText("ألصق المفتاح هنا — لن يظهر بعد الحفظ")
            form.addRow("API Key:", key_input)
            actions = QHBoxLayout()
            save = QPushButton("حفظ المفتاح المشفّر")
            save.setObjectName("oauthContinue")
            save.clicked.connect(lambda: _save_api_key(item, key_input, state, dialog))
            actions.addWidget(save)
            remove = QPushButton("حذف المفتاح")
            remove.setObjectName("appSecondary")
            remove.clicked.connect(lambda: _remove_api_key(item, state, dialog))
            actions.addWidget(remove)
            layout.addLayout(actions)
            if item.get("mcp_name"):
                discover = QPushButton("اختبار الاتصال واكتشاف الأدوات")
                discover.setObjectName("appSecondary")
                discover.clicked.connect(
                    lambda: test_custom_mcp_connection(item, dialog, state)
                )
                layout.addWidget(discover)
                if existing_server(item) is not None:
                    remove_setup_button = QPushButton("إزالة إعداد الخادم ومفتاحه")
                    remove_setup_button.setObjectName("appSecondary")
                    remove_setup_button.clicked.connect(lambda: remove_app_configuration(item, dialog))
                    layout.addWidget(remove_setup_button)
        elif item["kind"] == "restricted":
            note = QLabel("هذه البطاقة لا تبدأ اتصالًا حتى يوافق مزود الخدمة على تطبيق VEIO أو تسجل تطبيق OAuth خاصًا بك.")
            note.setWordWrap(True)
            layout.addWidget(note)
        else:
            _build_custom_mcp_form(item, layout, dialog)
        close_button = QPushButton("إغلاق")
        close_button.setObjectName("appSecondary")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button, 0, Qt.AlignLeft)
        dialog.exec()

    def _save_api_key(item: dict[str, Any], key_input: QLineEdit, state: QLabel, dialog: QDialog) -> None:
        if credential_store is None:
            QMessageBox.warning(dialog, "مخزن المفاتيح غير متاح", "مخزن Windows DPAPI غير متاح.")
            return
        value = key_input.text().strip()
        try:
            credential_store.set_secret(item["key_env"], value)
            if item.get("mcp_name") and manager is not None:
                manager._reload_integration_hub()
        except Exception as exc:
            QMessageBox.warning(dialog, "تعذر حفظ المفتاح", str(exc))
            return
        key_input.clear()
        state.setText(_tr("تم حفظ المفتاح داخل مخزن Windows DPAPI."))
        refresh_status()
        QMessageBox.information(dialog, "تم الحفظ", "حُفظ المفتاح مشفرًا على هذا الجهاز. لن يُعرض مرة أخرى.")

    def _remove_api_key(item: dict[str, Any], state: QLabel, dialog: QDialog) -> None:
        if credential_store is None:
            return
        answer = QMessageBox.question(
            dialog, "حذف المفتاح", f"حذف مفتاح {item['name']} من مخزن هذا الجهاز؟",
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            credential_store.delete_secret(item["key_env"])
            if item.get("mcp_name") and manager is not None:
                manager._reload_integration_hub()
            state.setText(_tr("تم حذف المفتاح من هذا الجهاز."))
            refresh_status()
        except Exception as exc:
            QMessageBox.warning(dialog, "تعذر حذف المفتاح", str(exc))

    def _build_custom_mcp_form(item: dict[str, Any], layout: QVBoxLayout, dialog: QDialog) -> None:
        if manager is None:
            return
        form = QFormLayout()
        name = QLineEdit()
        name.setPlaceholderText("my_server")
        label = QLineEdit()
        label.setPlaceholderText("اسم الخادم")
        endpoint = QLineEdit()
        endpoint.setPlaceholderText("https://example.com/mcp")
        auth = QComboBox()
        auth.addItem("OAuth 2.1 (تسجيل بالمتصفح)", "oauth")
        auth.addItem("API Key (مخزن DPAPI)", "key")
        secret = QLineEdit()
        secret.setObjectName("secretInput")
        secret.setEchoMode(QLineEdit.Password)
        secret.setPlaceholderText("API Key — لا يُكتب في integrations.json")
        secret_label = QLabel("مفتاح API")
        client_id = QLineEdit()
        client_id.setPlaceholderText("OAuth Client ID (اختياري إذا كان الخادم يدعم DCR)")
        client_secret = QLineEdit()
        client_secret.setEchoMode(QLineEdit.Password)
        client_secret.setPlaceholderText("OAuth Client Secret")
        oauth_method = QComboBox()
        oauth_method.addItem("Public client (بدون Secret)", "none")
        oauth_method.addItem("Client Secret — POST", "client_secret_post")
        oauth_method.addItem("Client Secret — Basic", "client_secret_basic")
        scope = QLineEdit()
        scope.setPlaceholderText("OAuth scopes (اختياري)")
        form.addRow("الاسم:", name)
        form.addRow("اسم العرض:", label)
        form.addRow("HTTPS endpoint:", endpoint)
        form.addRow("المصادقة:", auth)
        form.addRow(secret_label, secret)
        form.addRow("OAuth Client ID:", client_id)
        form.addRow("OAuth Client Secret:", client_secret)
        form.addRow("OAuth Client Auth:", oauth_method)
        form.addRow("OAuth Scopes:", scope)
        layout.addLayout(form)

        def update_custom_auth_fields() -> None:
            is_key = auth.currentData() == "key"
            secret.setVisible(is_key)
            secret_label.setVisible(is_key)
            client_id.setVisible(not is_key)
            client_secret.setVisible(not is_key)
            oauth_method.setVisible(not is_key)
            scope.setVisible(not is_key)
            if is_key:
                client_id.clear()
                client_secret.clear()
                scope.clear()
        auth.currentIndexChanged.connect(update_custom_auth_fields)
        update_custom_auth_fields()

        note = QLabel(
            "إضافة الخادم تحفظ الإعداد فقط ولا تتصل به. استخدم HTTPS وتحقق من الناشر. "
            "تُحفظ المفاتيح وOAuth client secrets في DPAPI؛ integrations.json يحتوي أسماء متغيرات البيئة فقط."
        )
        note.setObjectName("appsHint")
        note.setWordWrap(True)
        layout.addWidget(note)
        add = QPushButton("إضافة إعداد الخادم")
        add.setObjectName("oauthContinue")

        def add_custom() -> None:
            server_name = name.text().strip()
            use_oauth = auth.currentData() == "oauth"
            normalized = "".join(ch if ch.isalnum() else "_" for ch in server_name.upper())
            key_env = f"VEIO_MCP_{normalized}_TOKEN" if not use_oauth else ""
            client_id_env = f"VEIO_MCP_{normalized}_CLIENT_ID" if use_oauth and client_id.text().strip() else ""
            client_secret_env = f"VEIO_MCP_{normalized}_CLIENT_SECRET" if use_oauth and client_secret.text().strip() else ""
            oauth_method_value = str(oauth_method.currentData() or "none") if use_oauth else "none"
            if not use_oauth and not secret.text().strip():
                QMessageBox.information(dialog, "مفتاح مطلوب", "أدخل API Key أو اختر OAuth 2.1.")
                return
            if use_oauth and client_secret_env and not client_id_env:
                QMessageBox.information(dialog, "بيانات OAuth غير مكتملة", "أدخل Client ID بجانب Client Secret، أو اترك الاثنين فارغين لاستخدام DCR.")
                return
            if use_oauth and oauth_method_value in {"client_secret_post", "client_secret_basic"} and not client_secret_env:
                QMessageBox.information(dialog, "Client Secret مطلوب", "طريقة المصادقة المختارة تتطلب Client Secret.")
                return
            if credential_store is None and (not use_oauth or client_id_env):
                QMessageBox.warning(dialog, "مخزن المفاتيح غير متاح", "مخزن Windows DPAPI غير متاح؛ لم يتم حفظ أي بيانات اعتماد.")
                return
            try:
                record = manager.add_mcp_server(
                    name=server_name,
                    label=label.text().strip(),
                    url=endpoint.text().strip(),
                    key_env=key_env,
                    oauth_enabled=use_oauth,
                    oauth_client_id_env=client_id_env,
                    oauth_client_secret_env=client_secret_env,
                    oauth_scope=scope.text().strip() if use_oauth else "",
                    oauth_auth_method=oauth_method_value,
                )
                try:
                    if key_env:
                        credential_store.set_secret(key_env, secret.text())
                    if client_id_env:
                        credential_store.set_secret(client_id_env, client_id.text())
                    if client_secret_env:
                        credential_store.set_secret(client_secret_env, client_secret.text())
                except Exception:
                    if key_env or client_id_env or client_secret_env:
                        for secret_name in (key_env, client_id_env, client_secret_env):
                            if secret_name:
                                try:
                                    credential_store.delete_secret(secret_name)
                                except Exception:
                                    pass
                    manager.remove_mcp_server(server_name)
                    raise
                register_custom_app(record)
                QMessageBox.information(
                    dialog,
                    "تمت الإضافة",
                    "تم حفظ إعداد الخادم وظهر الآن في قائمة التطبيقات. لم يبدأ أي اتصال بعد.",
                )
                refresh_status()
                filter_apps()
                dialog.accept()
            except Exception as exc:
                QMessageBox.warning(dialog, "تعذر إضافة الخادم", str(exc))
        add.clicked.connect(add_custom)
        layout.addWidget(add)

    def open_model_dialog(item: dict[str, Any]) -> None:
        dialog = QDialog(page)
        dialog.setWindowTitle(_tr("ربط " + item["name"]))
        dialog.setMinimumWidth(480)
        dialog.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(dialog)
        heading = QLabel(item["name"])
        heading.setObjectName("appsTitle")
        layout.addWidget(heading)
        desc = QLabel(item["description"])
        desc.setWordWrap(True)
        layout.addWidget(desc)
        form = QFormLayout()
        key_input = QLineEdit()
        key_input.setObjectName("secretInput")
        key_input.setEchoMode(QLineEdit.Password)
        key_input.setPlaceholderText("API Key — محفوظ محليًا ومشفّر")
        form.addRow("مفتاح API:", key_input)
        model_label = QLabel(item["model"])
        model_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        form.addRow("النموذج:", model_label)
        layout.addLayout(form)
        info = QLabel("لن يتم إرسال طلب اختبار مدفوع تلقائيًا. بعد حفظ المفتاح يمكنك اختيار النموذج وإرسال رسالة تجريبية بنفسك.")
        info.setObjectName("appsHint")
        info.setWordWrap(True)
        layout.addWidget(info)
        row = QHBoxLayout()
        save = QPushButton("حفظ واختيار النموذج")
        save.setObjectName("oauthContinue")
        save.clicked.connect(lambda: _save_model_key(item, key_input, dialog))
        row.addWidget(save)
        close = QPushButton("إغلاق")
        close.setObjectName("appSecondary")
        close.clicked.connect(dialog.accept)
        row.addWidget(close)
        layout.addLayout(row)
        dialog.exec()

    def _save_model_key(item: dict[str, Any], key_input: QLineEdit, dialog: QDialog) -> None:
        if credential_store is None:
            QMessageBox.warning(dialog, "مخزن المفاتيح غير متاح", "مخزن Windows DPAPI غير متاح.")
            return
        try:
            credential_store.set_secret(item["key_env"], key_input.text())
            if not callable(on_model_selected):
                raise RuntimeError("لا توجد وصلة لتغيير النموذج داخل التطبيق.")
            selected = on_model_selected(item["provider"], item["model"])
            if selected is False:
                raise RuntimeError("لم ينجح تغيير مزود المحادثة؛ لم يتم تأكيد اختيار النموذج.")
        except Exception as exc:
            QMessageBox.warning(dialog, "تعذر إعداد النموذج", str(exc))
            return
        key_input.clear()
        refresh_status()
        QMessageBox.information(dialog, "تم إعداد النموذج", f"تم حفظ المفتاح مشفرًا واختيار {item['model']}. لم يتم تنفيذ طلب API تلقائي.")

    def app_action(item: dict[str, Any]) -> None:
        open_app_details(item)

    def register_custom_app(record: dict[str, Any]) -> None:
        name = str(record.get("name", "") or "").strip()
        if not name:
            return
        item_id = "custom:" + name
        if any(existing_id == item_id for existing_id in status_chips):
            return
        oauth_enabled = bool(record.get("oauth_enabled"))
        item = {
            "id": item_id,
            "name": str(record.get("label", name) or name),
            "letter": str(record.get("label", name) or name)[:2].upper(),
            "category": "automation",
            "description": "خادم MCP مخصص أضفته إلى VEIO. الأدوات المتاحة تُكتشف بعد الموافقة والاتصال.",
            "kind": "oauth" if oauth_enabled else "api_key",
            "mcp_name": name,
            "endpoint": str(record.get("url", "") or ""),
            "client_id_env": str(record.get("oauth_client_id_env", "") or ""),
            "client_secret_env": str(record.get("oauth_client_secret_env", "") or ""),
            "oauth_method": str(record.get("oauth_auth_method", "none") or "none"),
            "oauth_scope": str(record.get("oauth_scope", "") or ""),
            "key_env": str(record.get("key_env", "") or ""),
            "access": "تعتمد على صلاحيات خادم MCP. كل اكتشاف أدوات أو استدعاء يمر عبر موافقة VEIO المركزية.",
            "requirements": "راجع المصدر وترخيص الخادم والأدوات قبل الاستخدام.",
            "source": "",
        }
        chip = QLabel("")
        status_chips[item_id] = chip
        card = make_card(item, chip, lambda item=item: app_action(item))
        app_cards.append((card, item))

    for item in APP_CATALOG:
        chip = QLabel("")
        status_chips[item["id"]] = chip
        card = make_card(item, chip, lambda item=item: app_action(item))
        app_cards.append((card, item))

    # Restore user-defined MCP connectors after a restart without making network calls.
    catalog_server_names = {
        str(item.get("mcp_name", "") or "").lower()
        for item in APP_CATALOG
        if item.get("mcp_name")
    }
    if manager is not None:
        try:
            for saved_server in manager.list_mcp_servers():
                saved_name = str(saved_server.get("name", "") or "").lower()
                if saved_name and saved_name not in catalog_server_names:
                    register_custom_app(saved_server)
        except Exception:
            # An optional/malformed integrations file must not break Settings.
            pass

    def refresh_status() -> None:
        for card, item in app_cards:
            chip = status_chips[item["id"]]
            state, connected = _card_status(item, manager, integration_hub, credential_store)
            set_status(chip, state, connected)
        for card, item in model_cards:
            chip = card.findChild(QLabel, "appMeta")
            if chip is not None:
                has_key = bool(os.environ.get(item["key_env"], "").strip())
                if credential_store is not None:
                    try:
                        has_key = has_key or credential_store.has_secret(item["key_env"])
                    except Exception:
                        pass
                current = bool(
                    model_router is not None
                    and model_router.provider == item["provider"]
                    and model_router.model == item["model"]
                )
                set_status(chip, "النموذج الحالي" if current else "مفتاح محفوظ" if has_key else "يحتاج مفتاحًا", current)

    def filter_apps() -> None:
        query = search.text().strip().casefold()
        selected = category.currentData()
        visible = []
        for card, item in app_cards:
            match_query = not query or query in (item["name"] + " " + item["description"] + " " + item["category"]).casefold()
            match_category = selected == "all" or item["category"] == selected
            card.setVisible(match_query and match_category)
            if match_query and match_category:
                visible.append(card)
        while grid.count():
            grid.takeAt(0)
        for i, card in enumerate(visible):
            grid.addWidget(card, i // 2, i % 2)

    search.textChanged.connect(filter_apps)
    category.currentIndexChanged.connect(filter_apps)
    refresh_button.clicked.connect(refresh_status)
    filter_apps()

    for item in MODEL_CATALOG:
        chip = QLabel("")
        model_cards.append((
            make_card(item, chip, lambda item=item: open_model_dialog(item)),
            item,
        ))
    for i, (card, _item) in enumerate(model_cards):
        models_grid.addWidget(card, i // 2, i % 2)

    refresh_status()
    return page
