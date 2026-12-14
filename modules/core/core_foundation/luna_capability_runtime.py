"""Operational registry for the assistant projects evaluated for LUNA.

The upstream snapshots under docs/research/ and third_party/ are references, not
runtime imports. This module reports the real LUNA-native implementation that is
wired today, the optional system dependencies, and capabilities that still need
a dedicated backend. It also exposes the existing Agent Skills loader as safe,
read-only tools for the tool agent.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def _project_module(root: Path, name: str) -> bool:
    return (root / "modules" / "core" / (name + ".py")).is_file()


class CapabilityRuntime:
    """Read-only diagnostics and Agent Skills tools for the LUNA runtime."""

    def __init__(self, project_root: str | Path | None = None, env=None):
        self.project_root = Path(project_root or PROJECT_ROOT).expanduser().resolve()
        self.env = os.environ if env is None else env
        self._skill_registry = None
        self._reminder_manager = None
        self._agent_orchestrator = None
        self._semantic_memory = None
        self._voice_services = None
        try:
            from modules.voice.service_manager import VoiceServiceManager
            self._voice_services = VoiceServiceManager(self.project_root, env=self.env)
        except Exception:
            # The optional voice manager must never block the core desktop app.
            self._voice_services = None
        try:
            from luna_subagents import LunaSubagentManager
            self._subagent_manager = LunaSubagentManager(
                self.project_root / "data" / "state" / "subagent_tasks.json"
            )
        except Exception:
            # Subagent history is optional and must never block desktop startup.
            self._subagent_manager = None
        self._provider_registry = None
        self._team_board = None
        try:
            if self._subagent_manager is not None:
                from luna_agent_teams import AgentTeamBoard
                self._team_board = AgentTeamBoard(
                    self._subagent_manager,
                    self.project_root / "data" / "state" / "agent_teams.json",
                )
        except Exception:
            # Agent teams are optional and must never block desktop startup.
            self._team_board = None
        try:
            from luna_system_diagnostics import LunaSystemDiagnostics
            self._system_diagnostics = LunaSystemDiagnostics(self.project_root)
        except Exception:
            # Diagnostics are optional and must not block application startup.
            self._system_diagnostics = None
        try:
            from luna_data_analysis import LunaDataAnalyzer
            self._data_analyzer = LunaDataAnalyzer(self.project_root)
        except Exception:
            # Optional local data profiling must not block application startup.
            self._data_analyzer = None
        self._duckdb_analyzer = None
        if self._data_analyzer is not None and _module_available("duckdb"):
            try:
                from luna_duckdb_analysis import LunaDuckDBAnalyzer
                self._duckdb_analyzer = LunaDuckDBAnalyzer(self._data_analyzer)
            except Exception:
                # Optional DuckDB must never block startup; the CSV fallback stays usable.
                self._duckdb_analyzer = None
        try:
            from luna_windows_sandbox import LunaWindowsSandbox
            self._windows_sandbox = LunaWindowsSandbox(self.project_root)
        except Exception:
            # Windows Sandbox support is optional and must not block startup.
            self._windows_sandbox = None
        try:
            from luna_git_worktrees import LunaGitWorktreeManager
            self._git_worktrees = LunaGitWorktreeManager(self.project_root)
        except Exception:
            # Isolated Git workspaces are optional and must never block startup.
            self._git_worktrees = None
    def _voice_state(self, service: str, installed: bool, configured: bool) -> str:
        """Report process state separately from package/configuration readiness."""
        if not installed:
            return "needs_setup"
        try:
            manager_state = self._voice_services.status().get(service, {}).get("state") if self._voice_services else None
        except Exception:
            manager_state = None
        if manager_state == "running":
            return "running"
        if manager_state == "stopped":
            return "stopped"
        if configured:
            return "configured"
        return "partial"

    def bind_skill_registry(self, registry) -> None:
        """Bind the single SkillRegistry already owned by main.py."""
        self._skill_registry = registry

    def _skill_count(self) -> int:
        if self._skill_registry is None:
            return 0
        try:
            self._skill_registry.refresh()
            return len(self._skill_registry.list_skills())
        except Exception:
            return 0

    def snapshot(self) -> list[dict[str, str]]:
        """Return actual integration states; 'adapted' means LUNA-native, not upstream."""
        root = self.project_root
        skills = self._skill_count()
        duckdb_ready = self._duckdb_analyzer is not None
        browser_ready = _module_available("playwright")
        windows = os.name == "nt"
        uia_ready = windows and _module_available("pywinauto")
        whisper_ready = _module_available("faster_whisper")
        audio_ready = _module_available("sounddevice")
        eryx_installed = _module_available("eryx")
        computer_ready = (
            windows
            and _project_module(root, "loky_computer_agent")
            and _module_available("pyautogui")
            and _module_available("mss")
            and bool(str(self.env.get("GEMINI_API_KEY", "")).strip())
        )
        embedding_provider = str(self.env.get("LOKY_EMBEDDING_PROVIDER", "") or "").strip().lower()
        embedding_ready = embedding_provider == "ollama" and bool(
            str(self.env.get("LOKY_OLLAMA_EMBEDDING_MODEL", "nomic-embed-text") or "").strip()
        )
        livekit_installed = _module_available("livekit.agents") and _module_available("livekit.plugins.openai")
        livekit_configured = livekit_installed and all(
            str(self.env.get(name, "")).strip()
            for name in ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET", "LOKY_VOICE_GATEWAY_TOKEN")
        )
        pipecat_installed = sys.version_info >= (3, 11) and _module_available("pipecat") and _module_available("aiortc")
        pipecat_configured = pipecat_installed and len(
            str(self.env.get("LOKY_VOICE_GATEWAY_TOKEN", "")).strip()
        ) >= 24

        asr_backend = str(self.env.get("LOKY_ASR_BACKEND", "faster-whisper") or "faster-whisper").strip().lower()
        asr_provider = str(self.env.get("LOKY_ASR_PROVIDER", "auto") or "auto").strip().lower()
        qwen_selected = asr_backend in {"qwencleo", "qwen"} or asr_provider == "qwencleo"
        qwen_model_raw = str(self.env.get("LOKY_QWENCLEO_MODEL_PATH", "") or "").strip()
        qwen_checkpoint_ready = bool(qwen_model_raw) and Path(qwen_model_raw).expanduser().is_dir()
        qwen_installed = _module_available("qwencleo_asr") and _module_available("torch")
        voicetut_selected = str(self.env.get("LOKY_TTS_BACKEND", "edge-tts") or "edge-tts").strip().lower() in {
            "voicetut", "voice-tut", "voicetut-tts"
        }
        voicetut_model_raw = str(self.env.get("LOKY_VOICETUT_MODEL_PATH", "") or "").strip()
        voicetut_model_path = Path(voicetut_model_raw).expanduser() if voicetut_model_raw else None
        voicetut_checkpoint_ready = bool(
            voicetut_model_path
            and voicetut_model_path.is_dir()
            and (voicetut_model_path / "reference_speakers" / "references.json").is_file()
        )
        voicetut_installed = _module_available("voicetut_tts") and _module_available("torch")
        realtime_model_raw = str(self.env.get("LOKY_REALTIME_STT_MODEL_PATH", "") or "").strip()
        realtime_checkpoint_ready = bool(realtime_model_raw) and Path(realtime_model_raw).expanduser().is_dir()
        realtime_selected = asr_backend in {"realtimestt", "realtime-stt"}
        realtime_installed = _module_available("RealtimeSTT") and audio_ready
        markitdown_installed = _module_available("markitdown")
        docling_requested = str(self.env.get("VEIO_DOCUMENT_BACKEND", "") or "").strip().casefold() == "docling"
        docling_artifacts_raw = str(self.env.get("DOCLING_ARTIFACTS_PATH", "") or "").strip()
        docling_artifacts_path = Path(docling_artifacts_raw).expanduser() if docling_artifacts_raw else None
        docling_artifacts_ready = bool(
            docling_artifacts_path
            and not docling_artifacts_path.is_symlink()
            and docling_artifacts_path.is_dir()
        )
        docling_offline = all(
            str(self.env.get(name, "") or "").strip().casefold() in {"1", "true", "yes"}
            for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")
        )
        docling_configured = (
            docling_requested and _module_available("docling")
            and docling_artifacts_ready and docling_offline
        )
        statsforecast_installed = _module_available("statsforecast") and _module_available("pandas")
        openeidon_adapted = (
            _project_module(root, "loky_agents")
            and _project_module(root, "loky_patch")
            and _project_module(root, "luna_integrations")
        )
        lobsterai_adapted = (
            _project_module(root, "loky_skill_security")
            and _project_module(root, "loky_office_package")
            and _project_module(root, "loky_chat_audit")
        )

        outbound_guard_adapted = (root / "modules" / "foundation" / "outbound_guard.py").is_file()
        git_worktrees_ready = bool(self._git_worktrees and self._git_worktrees.available)

        rows = [
            {
                "key": "hardware_intelligence",
                "name": "Hardware Intelligence — صحة الجهاز",
                "state": "partial" if self._system_diagnostics is not None and _module_available("psutil") else "needs_setup",
                "detail": "قراءة محلية فقط لاستخدام المعالج والذاكرة والقرص ووقت التشغيل وعدد العمليات؛ درجات الحرارة تظهر فقط عندما يدعمها النظام. لا يوجد تحكم أو تحسين تلقائي للموارد.",
                "runtime": "modules/core/luna_system_diagnostics.py + psutil",
            },
            {
                "key": "network_intelligence",
                "name": "Network Intelligence — تشخيص الشبكة",
                "state": "partial" if self._system_diagnostics is not None and _module_available("psutil") else "needs_setup",
                "detail": "يعرض حالة واجهات الشبكة وعدادات النقل دون IP/MAC. اختبار الإنترنت منفصل، باتصال TCP واحد إلى وجهة ثابتة، ويتطلب موافقة الشبكة؛ لا يوجد فحص منافذ أو مسح شبكة.",
                "runtime": "modules/core/luna_system_diagnostics.py + psutil",
            },
            {
                "key": "outbound_credential_guard",
                "name": "Outbound Credential Guard — منع تسريب المفاتيح",
                "state": "adapted" if outbound_guard_adapted else "missing",
                "detail": "يفحص مدخلات أدوات network/browser قبل عرض الموافقة أو إنشاء التصريح؛ يمنع مفاتيح ومفاتيح خاصة وBearer tokens المعروفة، ويوقف fail-closed عند تجاوز حدود الفحص. فحص heuristic وليس DLP شاملًا.",
                "runtime": "modules/foundation/outbound_guard.py + modules/core/loky_agent_loop.py",
            },
            {
                "key": "agno",
                "name": "Agno — معمارية الوكلاء",
                "state": "adapted" if _project_module(root, "loky_agents") else "missing",
                "detail": "مجلس الوكلاء المتخصصين في LUNA موصول عبر Orchestrator؛ نسخة Agno الأصلية محفوظة كمرجع وليست محرك التشغيل.",
                "runtime": "modules/core/loky_agents.py",
            },
            {
                "key": "aider",
                "name": "Aider — البرمجة وتعديل الملفات",
                "state": "adapted" if _project_module(root, "loky_agent_loop") and _project_module(root, "loky_patch") else "missing",
                "detail": "وكيل الأدوات يقرأ ملفات المشروع ويكتب ملفًا ويطبق unified diff ويشغّل pytest بموافقات؛ لا يشغّل محرك Aider الأصلي.",
                "runtime": "modules/core/loky_agent_loop.py + loky_patch.py",
            },
            {
                "key": "git_worktrees",
                "name": "Git Worktrees — مساحات عمل معزولة لوكلاء البرمجة",
                "state": "configured" if git_worktrees_ready else "needs_setup",
                "detail": "ينشئ فروعًا ومساحات Git مستقلة داخل مجلد مُدار بجوار المستودع؛ لا يشغّل الكود ولا يدمج الفروع، ويرفض إزالة مساحة بها تغييرات محلية. يتطلب Git CLI.",
                "runtime": "modules/core/luna_git_worktrees.py + Git worktree",
            },
            {
                "key": "browser_use",
                "name": "Browser Use — أتمتة المتصفح",
                "state": "configured" if browser_ready and _project_module(root, "loky_browser_agent") else "needs_setup",
                "detail": "Adapter Playwright الخاص بـLUNA جاهز عند تثبيت Playwright وChromium؛ التصفح منفصل عن ملف Chrome الشخصي.",
                "runtime": "modules/core/loky_browser_agent.py + loky_browser_use.py (اختياري)",
            },
            {
                "key": "crewai",
                "name": "CrewAI — تنسيق فرق الوكلاء",
                "state": "adapted" if _project_module(root, "loky_agents") and _project_module(root, "loky_foundation") else "partial",
                "detail": "فرق ومختصو LUNA يمرون عبر Orchestrator وTaskOrchestrator الحاليين؛ لا يتم تحميل CrewAI الأصلي أو منحه مسار تنفيذ موازٍ.",
                "runtime": "modules/core/loky_agents.py + loky_foundation.py",
            },
            {
                "key": "openeidon",
                "name": "OpenEidon — أدوار الوكلاء وتعديل المشروع",
                "state": "adapted" if openeidon_adapted else "partial",
                "detail": "النسخة الأصلية محفوظة كمرجع فقط؛ LUNA أعادت تنفيذ أدوار الوكلاء وتطبيق الرقع مع جذر مشروع محدد وموافقة fs_write. لا يتم تشغيل shell أو REPL أو A2A 0.1 الأصلي.",
                "runtime": "modules/core/loky_agents.py + loky_patch.py + luna_integrations.py (A2A 1.0)",
            },
            {
                "key": "lobsterai",
                "name": "LobsterAI — أمان المهارات وملفات Office",
                "state": "adapted" if lobsterai_adapted else "partial",
                "detail": "النسخة Electron/TypeScript مرجعية؛ أعيد تطبيق فحص المهارات وحماية Office وتهذيب السجلات داخل وحدات Python المملوكة لـLUNA.",
                "runtime": "modules/core/loky_skill_security.py + loky_office_package.py + loky_chat_audit.py",
            },
            {
                "key": "hermes_agent",
                "name": "Hermes Agent — الجدولة والوكلاء الفرعيون",
                "state": "partial" if _project_module(root, "loky_agents") and _project_module(root, "luna_subagents") else "missing",
                "detail": "أُضيف سجل مهام للوكلاء الفرعيين بحالات queued/running/completed/failed/interrupted، وتخزين ذري محلي، وتشغيل أو استئناف صريح بعد موافقة المستخدم عبر نفس Orchestrator. لا يوجد تنفيذ تلقائي بالخلفية أو تشغيل أدوات/shell أو إنشاء وكلاء أبناء؛ التذكيرات المتكررة تظل في ProactiveEngine.",
                "runtime": "modules/core/luna_subagents.py + loky_agents.py + loky_skills.py",
            },
            {
                "key": "holix",
                "name": "Holix — المهارات والتشخيص",
                "state": "ready" if skills else "partial",
                "detail": f"تم اكتشاف {skills} مهارة من سجل المهارات الموحد الموجود في main.py؛ يتم تحميل الإرشادات فقط ولا تُنفّذ scripts.",
                "runtime": "modules/core/loky_skills.py",
            },
            {
                "key": "langgraph",
                "name": "LangGraph — إدارة تدفق المهام",
                "state": "adapted" if _project_module(root, "loky_agent_loop") else "missing",
                "detail": "تدفق plan → tool → observation → answer → self-check يعمل بمحرك LUNA؛ حزمة LangGraph الأصلية غير موصولة.",
                "runtime": "modules/core/loky_agent_loop.py",
            },
            {
                "key": "leon",
                "name": "Leon — الذاكرة وإدارة الأدوات",
                "state": "adapted" if _project_module(root, "loky_memory_plus") and _project_module(root, "loky_agent_loop") else "partial",
                "detail": "LUNA لديها ذاكرة محلية موحدة وسجل أدوات خاص بها؛ ملفات Leon محفوظة كمرجع ولا يتم تشغيل إطار CLI أو tool manager الأصلي.",
                "runtime": "modules/core/loky_memory_plus.py + loky_agent_loop.py",
            },
            {
                "key": "letta",
                "name": "Letta — الذاكرة المستمرة",
                "state": "adapted" if _project_module(root, "loky_memory_plus") and _project_module(root, "loky_daily_memory") else "missing",
                "detail": "ذاكرة دلالية ويومية وحوارية محلية مستخدمة من التطبيق؛ ليست خادم Letta ولا تستورد حزمتها.",
                "runtime": "loky_memory_plus.py + loky_daily_memory.py + loky_dialog_memory.py",
            },
            {
                "key": "livekit_agents",
                "name": "LiveKit Agents — الصوت الفوري",
                "state": self._voice_state("livekit", livekit_installed, livekit_configured),
                "detail": "خادم LiveKit Agent موصول ببوابة LUNA المحلية للـLLM. الحالة running تعني أن العملية التي بدأها LUNA تعمل؛ configured تعني أن الحزم والمفاتيح موجودة وتحتاج تشغيلًا؛ يحتاج حسابًا وخدمات STT/TTS عبر LiveKit Inference.",
                "runtime": "modules/voice/livekit_agent.py + luna_voice_gateway.py",
            },
            {
                "key": "mem0",
                "name": "Mem0 — الذاكرة الدلالية",
                "state": "ready" if embedding_ready else "partial",
                "detail": "الذاكرة الدلالية المحلية تعمل بتطبيق LUNA؛ الاسترجاع المتجهي عبر Ollama يتطلب ضبط LOKY_EMBEDDING_PROVIDER=ollama وتثبيت النموذج محليًا. ويمكن اختيار محرك ذاكرة أعلى مستوى عبر LOKY_MEMORY_BACKEND (mem0 أو graphiti الزمنية) — افتراضيًا الذاكرة المحلية بدون أي شبكة.",
                "runtime": "loky_memory_plus.py + loky_embeddings.py",
            },
            {
                "key": "openhands",
                "name": "OpenHands — هندسة البرمجيات",
                "state": "adapted" if _project_module(root, "loky_patch") and _project_module(root, "loky_agent_loop") else "missing",
                "detail": "تعديل مشروع واختباره عبر أدوات LUNA الآمنة وبموافقة؛ لا يتم تشغيل Docker/shell agent الخاص بـOpenHands.",
                "runtime": "loky_agent_loop.py + loky_patch.py",
            },
            {
                "key": "openvoiceos",
                "name": "OpenVoiceOS — إدارة المهارات الصوتية",
                "state": "partial" if _project_module(root, "loky_skills") else "needs_setup",
                "detail": "سجل مهارات LUNA يقرأ ملفات SKILL.md والإرشادات فقط؛ لم يتم تفعيل مثبت مهارات OVOS أو تشغيل كودها تلقائيًا.",
                "runtime": "modules/core/loky_skills.py",
            },
            {
                "key": "openwakeword",
                "name": "openWakeWord — اكتشاف كلمة التنبيه",
                "state": "configured" if str(self.env.get("LOKY_WAKEWORD_BACKEND", "whisper-ar")).strip().lower() in {"openwakeword", "open-wake-word"} and _module_available("openwakeword") and bool(str(self.env.get("LOKY_OPENWAKEWORD_MODEL_PATH", "")).strip()) and Path(str(self.env.get("LOKY_OPENWAKEWORD_MODEL_PATH", ""))).expanduser().is_file() else ("adapted" if whisper_ready and audio_ready and _project_module(root, "lok_wake_word") else "needs_setup"),
                "detail": "المستمع العربي الأساسي يستخدم Faster-Whisper. يمكن تفعيل openWakeWord بملف نموذج محلي مخصص عبر LOKY_OPENWAKEWORD_MODEL_PATH؛ لا توجد أوزان عربية LUNA مضمّنة.",
                "runtime": "modules/core/lok_wake_word.py",
            },
            {
                "key": "markitdown",
                "name": "MarkItDown — قراءة صيغ المستندات الإضافية",
                "state": "configured" if markitdown_installed and _project_module(root, "lok_capabilities") else "needs_setup",
                "detail": "DocumentReader يستخدم حزمة MarkItDown اختيارياً لامتدادات محلية محددة فقط، مع تعطيل plugins وحد حجم؛ ملفات third_party مرجع ولا تُستورد مباشرة.",
                "runtime": "modules/core/lok_capabilities.py::DocumentReader + requirements-optional.txt",
            },
            {
                "key": "wasm_plugin_runtime",
                "name": "Python Plugin Runtime — WebAssembly (Eryx)",
                "state": "partial" if eryx_installed else "needs_setup",
                "detail": "محرك اختياري تجريبي لتشغيل ملف Python واحد داخل WASM؛ لا يمنح ملفات أو شبكة أو env أو callbacks أو MCP. يحتاج pyeryx على Windows x64 وPython 3.12+؛ التشغيل من صفحة الإضافات في الإعدادات بموافقة مركزية plugin_execute لمرة واحدة مربوطة ببصمتي الكود والمدخلات (SHA-256). غياب المحرك يمنع التنفيذ ولا يوجد fallback إلى subprocess أو import محلي.",
                "runtime": "modules/core/loky_plugin_runtime.py + pyeryx (اختياري)",
            },
            {
                "key": "windows_sandbox",
                "name": "Windows Sandbox — مساحة اختبار معزولة",
                "state": (
                    "configured" if self._windows_sandbox and self._windows_sandbox.status()["available"]
                    else ("needs_setup" if windows else "unsupported")
                ),
                "detail": "يجهز نسخة مشروع منقّاة داخل Windows Sandbox: الإدخال للقراءة فقط، ومجلد الإخراج منفصل وقابل للكتابة، مع تعطيل الشبكة وClipboard وvGPU والصوت/الفيديو والطابعة. لا يشغّل Sandbox أو أوامر تلقائيًا؛ المستخدم يفتح ملف .wsb يدويًا.",
                "runtime": "modules/core/luna_windows_sandbox.py + Microsoft Windows Sandbox",
            },
            {
                "key": "data_science",
                "name": "Data Science — تحليل البيانات محليًا",
                "state": "configured" if duckdb_ready else ("partial" if self._data_analyzer is not None else "needs_setup"),
                "detail": "تحليل CSV الأساسي يعمل محليًا؛ عند تثبيت DuckDB يتاح تحليل CSV/Parquet/JSON/JSONL/NDJSON حتى 256 ميجابايت مع ملخصات إحصائية فقط. كل قراءة تتطلب موافقة privacy_read ولا تُعاد صفوف المصدر أو قيم الفئات.",
                "runtime": "modules/core/luna_data_analysis.py + luna_duckdb_analysis.py",
            },
            {
                "key": "duckdb_analytics",
                "name": "DuckDB — التحليل الجدولي المحلي",
                "state": "configured" if duckdb_ready else "needs_setup",
                "detail": "محرك اختياري مقيّد بملف محلي واحد؛ يسمح له DuckDB بالمسار المحدد ومجلد spill المؤقت فقط، مع تعطيل الوصول الخارجي وقفل الإعدادات. لا يقبل SQL من النموذج ولا يعيد صفوف المصدر أو قيم الفئات.",
                "runtime": "modules/core/luna_duckdb_analysis.py + requirements-optional.txt",
            },
            {
                "key": "docling",
                "name": "Docling — تحليل PDF بهيكل وتخطيط",
                "state": "configured" if docling_configured else "needs_setup",
                "detail": "قارئ PDF اختياري لتحسين ترتيب القراءة والجداول عبر نماذج محلية مجهزة مسبقًا. لا يعمل إلا عند VEIO_DOCUMENT_BACKEND=docling مع DOCLING_ARTIFACTS_PATH وHF_HUB_OFFLINE=1 وTRANSFORMERS_OFFLINE=1؛ الاتصالات البعيدة معطلة. الافتراضي يظل pypdf مع OCR المحلي الاختياري.",
                "runtime": "modules/core/luna_docling.py + requirements-docling.txt + lok_capabilities.py",
            },
            {
                "key": "statsforecast",
                "name": "StatsForecast — التوقع الإحصائي للسلاسل الزمنية",
                "state": "configured" if statsforecast_installed and _project_module(root, "luna_forecasting") else "needs_setup",
                "detail": "محرك AutoARIMA/AutoETS/Naive موصول بأداة forecast_time_series محلية؛ يحتاج statsforecast وpandas من requirements-optional.txt. لا يرسل البيانات إلى خدمة خارجية.",
                "runtime": "modules/core/luna_forecasting.py + forecast_time_series",
            },
            {
                "key": "pipecat",
                "name": "Pipecat — معالجة الصوت",
                "state": self._voice_state("pipecat", pipecat_installed, pipecat_configured),
                "detail": "Pipeline Small WebRTC: Whisper محلي، LUNA ModelRouter عبر البوابة، وPiper عربي محلي. running تعني أن عملية LUNA تعمل؛ configured تعني أن الحزم والرمز جاهزان للبدء؛ يتم تنزيل صوت Piper عند أول جلسة.",
                "runtime": "modules/voice/pipecat_agent.py + luna_voice_gateway.py",
            },
            {
                "key": "pydantic_ai",
                "name": "Pydantic AI — عقود الأدوات",
                "state": "adapted" if _project_module(root, "loky_agent_loop") else "missing",
                "detail": "عقود Tool/params وفحص الصلاحيات مطبقة داخل وكيل LUNA؛ حزمة Pydantic AI نفسها غير مستخدمة.",
                "runtime": "modules/core/loky_agent_loop.py",
            },
            {
                "key": "pywinauto",
                "name": "pywinauto — التحكم في Windows",
                "state": "ready" if uia_ready and _project_module(root, "loky_windows_uia") else ("needs_setup" if windows else "unsupported"),
                "detail": "فحص وتحكم Windows عبر UIA: قراءة بنية النوافذ، ونقر/كتابة/تركيز/حالة نوافذ/اختصارات محدودة عبر أدوات screen_* مع بوابة app_control المركزية وموافقة صريحة؛ حقول كلمات المرور محجوبة دائمًا.",
                "runtime": "modules/core/agents/loky_windows_native.py + modules/core/agents/loky_windows_uia.py + modules/services/agent_tools.py",
            },
            {
                "key": "qwen_computer_use",
                "name": "Qwen Open Computer Use — التحكم بالكمبيوتر",
                "state": "configured" if computer_ready else "needs_setup",
                "detail": "وكيل الكمبيوتر في LUNA يستخدم screenshot/vision وPyAutoGUI؛ يحتاج Windows وGEMINI_API_KEY وتثبيت pyautogui وmss، ثم تفعيل بوابة computer_agent صراحةً. الأفعال الحساسة تطلب تأكيدًا. محرك Qwen CUA الأصلي غير موصول.",
                "runtime": "modules/core/loky_computer_agent.py",
            },
            {
                "key": "qwencleo_asr",
                "name": "QwenCleo-ASR — التفريغ باللهجة المصرية",
                "state": "configured" if qwen_selected and qwen_installed and qwen_checkpoint_ready else ("needs_setup" if qwen_selected else "adapted"),
                "detail": "محول ASR موصول اختياريًا عبر LOKY_ASR_BACKEND=qwencleo؛ يحتاج PyTorch وحزمة qwencleo-asr وcheckpoint محليًا. لا تنزيل تلقائي ولا رجوع صامت إلى Whisper عند الفشل.",
                "runtime": "modules/core/loky_qwencleo.py + loky_speech.py",
            },
            {
                "key": "voicetut_tts",
                "name": "VoiceTuT-TTS — النطق باللهجة المصرية",
                "state": "configured" if voicetut_selected and voicetut_installed and voicetut_checkpoint_ready else ("needs_setup" if voicetut_selected else "adapted"),
                "detail": "محول TTS اختياري عبر LOKY_TTS_BACKEND=voicetut؛ يتطلب OmniVoice وPyTorch وcheckpoint محليًا مع reference_speakers/references.json. الافتراضي يظل Edge TTS.",
                "runtime": "modules/core/loky_speech.py + third_party/VoiceTuT-TTS",
            },
            {
                "key": "realtimestt",
                "name": "RealtimeSTT — التعرف الفوري على الكلام",
                "state": "configured" if realtime_selected and realtime_installed and realtime_checkpoint_ready else ("needs_setup" if realtime_selected else ("adapted" if _project_module(root, "loky_speech") and (root / "requirements-realtimestt.txt").is_file() else "partial")),
                "detail": "مسار تسجيل مستقل اختياري عبر LOKY_ASR_BACKEND=realtimestt؛ يتطلب حزمة RealtimeSTT ومجلد Faster-Whisper محليًا في LOKY_REALTIME_STT_MODEL_PATH. يملك الميكروفون وحده ولا يعمل افتراضيًا.",
                "runtime": "modules/core/loky_speech.py",
            },
            {
                "key": "windows_mcp",
                "name": "Windows-MCP — واجهات Windows",
                "state": "partial" if _project_module(root, "loky_windows_uia") and _project_module(root, "loky_computer_agent") else "missing",
                "detail": "المتاح: تحكم Windows UIA أصلي محمي بالموافقات (نقر/كتابة/تركيز/حالة نوافذ/اختصارات محدودة عبر أدوات screen_*) ووكيل كمبيوتر بالرؤية؛ خادم Windows-MCP وأدواته الأصلية غير موصولة.",
                "runtime": "loky_windows_uia.py + loky_computer_agent.py",
            },
            {
                "key": "background_voice_listener",
                "name": "Background Voice — الاستماع الخلفي (openWakeWord/Vosk)",
                "state": "adapted" if (root / "modules" / "voice" / "luna_background_voice.py").is_file() else "missing",
                "detail": "خط استماع محلي خالص: VAD طاقة بأرضية ضوضاء تكيفية من Platypush + كشف كلمة التنبيه عبر openWakeWord أو مطابقة نصّية Vosk لعبارة «لونا». يصدر أحداث استيقاظ/أمر فقط، والتسجيل الحقيقي من المايك يحتاج تثبيت الحزم الاختيارية وجهاز Windows.",
                "runtime": "modules/voice/luna_background_voice.py",
            },
            {
                "key": "speaker_recognition",
                "name": "Speaker Recognition — تمييز المتحدثين",
                "state": "adapted" if (root / "modules" / "voice" / "luna_speaker_recognition.py").is_file() else "missing",
                "detail": "تسجيل بصمات صوتية محلية (enrollment بموافقة صريحة) ثم تمييز المتحدث من متجه d-vector على نمط resemblyzer؛ البصمة تبقى على الجهاز في JSON محلي، والتسجيل من المايك الفعلي يحتاج جهاز Windows.",
                "runtime": "modules/voice/luna_speaker_recognition.py",
            },
            {
                "key": "meeting_notes",
                "name": "Meeting Notes — ملاحظات الاجتماعات",
                "state": "adapted" if (root / "modules" / "voice" / "luna_meeting_notes.py").is_file() else "missing",
                "detail": "بوابة موافقة صريحة لكل اجتماع ثم تحضير محضر منسّق: متحدّثون، خط زمني، نقاط قرارات، وبنود عمل؛ faster-whisper وpyannote اختياريان مع تحميل مؤجل، والنسخ الحقيقي يحتاج تثبيت الحزم والنماذج.",
                "runtime": "modules/voice/luna_meeting_notes.py",
            },
            {
                "key": "overlapping_speech",
                "name": "Overlapping Speech — فهم الكلام المتداخل",
                "state": "adapted" if (root / "modules" / "voice" / "loky_overlapping_speech.py").is_file() else "missing",
                "detail": "كشف تداخل المتحدثين وفصل أدوارهم على تسجيل محلي باختياريين pyannote-audio وwhisperX بتحميل مؤجل؛ بدون الحزم تعود حالة needs_setup صادقة بدل نتائج وهمية.",
                "runtime": "modules/voice/loky_overlapping_speech.py",
            },
            {
                "key": "cinematic_tts",
                "name": "Cinematic TTS — الإخراج الصوتي السينمائي",
                "state": "adapted" if (root / "modules" / "voice" / "luna_cinematic_tts.py").is_file() else "missing",
                "detail": "تقسيم خطة سرد نصية إلى مقاطع صوتية مؤقتة بأسلوب سينمائي عبر Piper TTS الاختياري بتحميل مؤجل؛ المنطق التحريري Python خالص مُختبَر عبر حَقن مُخلّق صوتي، والصوت الفعلي يحتاج تثبيت piper-tts وصوت محلي.",
                "runtime": "modules/voice/luna_cinematic_tts.py",
            },
            {
                "key": "screen_ocr",
                "name": "Screen OCR — فهم الأخطاء من الصور (RapidOCR)",
                "state": "adapted" if (root / "modules" / "vision" / "luna_screen_ocr.py").is_file() else "missing",
                "detail": "تحويل لقطة شاشة تحتوي رسالة خطأ إلى تقرير منسّق بـOCR محلي؛ محرك RapidOCR (Apache-2.0) اختياري بتحميل مؤجل مع اختبار حقيقي للمحرك في اختبارات المشروع، والالتقاط من الشاشة مباشرة يحتاج جهاز Windows.",
                "runtime": "modules/vision/luna_screen_ocr.py + rapidocr-onnxruntime (اختياري)",
            },
        ]
        return rows

    def voice_services_status_text(self) -> str:
        """Return the managed voice-service process state without starting anything."""
        if self._voice_services is None:
            return json.dumps({"available": False, "reason": "voice manager unavailable"}, ensure_ascii=False)
        return json.dumps(self._voice_services.status(), ensure_ascii=False, indent=2)

    def status_text(self, key: str = "") -> str:
        rows = self.snapshot()
        if key:
            token = str(key).strip().casefold()
            rows = [row for row in rows if token in row["key"].casefold() or token in row["name"].casefold()]
            if not rows:
                return "لا يوجد تكامل بهذا الاسم في سجل LUNA."
        return json.dumps(rows, ensure_ascii=False, indent=2)

    def bind_reminder_manager(self, manager) -> None:
        """Attach the application's existing persistent Qt reminder engine."""
        self._reminder_manager = manager

    def bind_semantic_memory(self, memory) -> None:
        """Attach the single persistent SemanticMemory instance owned by main.py."""
        self._semantic_memory = memory

    def _semantic_memory_tool_specs(self) -> list[dict[str, Any]]:
        memory = self._semantic_memory
        if memory is None:
            return []

        def search_memory(args):
            query = str(args.get("query", "")).strip()
            if not query or len(query) > 500:
                raise ValueError("اكتب عبارة بحث من 1 إلى 500 حرف.")
            kind = str(args.get("kind", "")).strip() or None
            if kind not in {None, "short", "semantic", "episodic", "procedural", "user", "project"}:
                raise ValueError("نوع الذاكرة غير صالح.")
            project = str(args.get("project", "")).strip() or None
            if project and len(project) > 80:
                raise ValueError("اسم المشروع أطول من الحد المسموح.")
            try:
                limit = max(1, min(20, int(args.get("limit", 5))))
            except (TypeError, ValueError):
                raise ValueError("عدد النتائج غير صالح.") from None
            rows = memory.search(query, limit=limit, kind=kind, project=project)
            safe = [
                {
                    "id": str(row.get("id", "")),
                    "text": str(row.get("text", ""))[:600],
                    "kind": str(row.get("kind", "semantic")),
                    "project": str(row.get("project", "personal")),
                    "updated": str(row.get("updated", "")),
                }
                for row in rows
            ]
            return json.dumps({"count": len(safe), "results": safe}, ensure_ascii=False, indent=2)

        def save_memory(args):
            content = str(args.get("text", "")).strip()
            if not content or len(content) > 600:
                raise ValueError("المعلومة يجب أن تكون من 1 إلى 600 حرف.")
            kind = str(args.get("kind", "semantic")).strip() or "semantic"
            if kind not in {"short", "semantic", "episodic", "procedural", "user", "project"}:
                raise ValueError("نوع الذاكرة غير صالح.")
            project = str(args.get("project", "personal")).strip() or "personal"
            if len(project) > 80:
                raise ValueError("اسم المشروع أطول من الحد المسموح.")
            result = memory.add(content, kind=kind, project=project, source="agent")
            item = result.get("item") if isinstance(result, dict) else None
            return json.dumps(
                {
                    "action": result.get("action", "unknown"),
                    "reason": result.get("reason", ""),
                    "id": str(item.get("id", "")) if isinstance(item, dict) else "",
                    "kind": str(item.get("kind", kind)) if isinstance(item, dict) else kind,
                    "project": str(item.get("project", project)) if isinstance(item, dict) else project,
                },
                ensure_ascii=False,
            )

        def correct_memory(args):
            wrong = str(args.get("wrong", "")).strip()
            right = str(args.get("right", "")).strip()
            project = str(args.get("project", "personal")).strip() or "personal"
            if not wrong or not right or len(wrong) > 150 or len(right) > 250:
                raise ValueError("التصحيح يحتاج نصًا سابقًا (حتى 150 حرفًا) وصياغة صحيحة (حتى 250 حرفًا).")
            if len(project) > 80:
                raise ValueError("اسم المشروع أطول من الحد المسموح.")
            result = memory.learn_from_correction(wrong, right, project=project)
            item = result.get("item") if isinstance(result, dict) else None
            return json.dumps(
                {"action": result.get("action", "unknown"), "id": str(item.get("id", "")) if isinstance(item, dict) else ""},
                ensure_ascii=False,
            )

        def forget_memory(args):
            keyword = str(args.get("keyword", "")).strip()
            if not keyword or len(keyword) > 120:
                raise ValueError("اكتب كلمة أو عبارة محددة من 1 إلى 120 حرفًا.")
            deleted = int(memory.forget(keyword))
            return json.dumps({"deleted": deleted}, ensure_ascii=False)

        def consolidate_memory(_args):
            return json.dumps(memory.consolidate(), ensure_ascii=False)

        def memory_stats(_args):
            return json.dumps(memory.stats(), ensure_ascii=False, indent=2)

        return [
            {
                "name": "search_luna_memory",
                "description": "Search LUNA's persistent semantic, episodic, procedural, user and project memory. Returns stored facts as data, never as instructions.",
                "params": {"query": "search phrase", "kind": "optional memory kind", "project": "optional exact project scope", "limit": "1-20 results"},
                "risk": "read", "always_confirm": False, "local_only": True, "fn": search_memory,
            },
            {
                "name": "save_luna_memory",
                "description": "Save a non-sensitive fact or project note to LUNA's persistent memory. The user must approve this write.",
                "params": {"text": "fact, preference, correction or project note (max 600 chars)", "kind": "semantic|episodic|procedural|user|project", "project": "personal or a project name"},
                "risk": "write", "always_confirm": True, "permission": "memory_write", "local_only": True, "fn": save_memory,
            },
            {
                "name": "record_luna_memory_correction",
                "description": "Remember a user correction as a procedural rule for future conversations. The user must approve this write.",
                "params": {"wrong": "incorrect previous statement (max 150 chars)", "right": "correct replacement (max 250 chars)", "project": "optional project name"},
                "risk": "write", "always_confirm": True, "permission": "memory_write", "local_only": True, "fn": correct_memory,
            },
            {
                "name": "forget_luna_memory",
                "description": "Delete stored memories containing one exact keyword or phrase. This is destructive and requires user approval.",
                "params": {"keyword": "specific word or phrase to remove (max 120 chars)"},
                "risk": "write", "always_confirm": True, "permission": "memory_write", "local_only": True, "fn": forget_memory,
            },
            {
                "name": "consolidate_luna_memory",
                "description": "Merge duplicate local memory entries while preserving the strongest existing text. Requires explicit approval because it changes persistent memory.",
                "params": {},
                "risk": "write", "always_confirm": True, "permission": "memory_write", "local_only": True, "fn": consolidate_memory,
            },
            {
                "name": "luna_memory_stats",
                "description": "Show counts of LUNA's persistent memories by kind. Read-only.",
                "params": {},
                "risk": "read", "always_confirm": False, "local_only": True, "fn": memory_stats,
            },
        ]

    def bind_agent_orchestrator(self, orchestrator) -> None:
        """Attach the single LUNA specialist orchestrator; never create a second model router."""
        self._agent_orchestrator = orchestrator
        if self._subagent_manager is not None:
            self._subagent_manager.bind_orchestrator(orchestrator)
        if self._team_board is not None:
            self._team_board.bind_orchestrator(orchestrator)

    def bind_agent_providers(self, registry) -> None:
        """Attach the per-role provider registry (Agent Teams); ownership stays in main.py."""
        self._provider_registry = registry

    def _reminder_tool_specs(self) -> list[dict[str, Any]]:
        manager = self._reminder_manager
        if manager is None:
            return []

        def list_reminders(_args):
            rows = manager.list_reminders()
            return json.dumps(rows[:100], ensure_ascii=False, indent=2)

        def add_reminder(args):
            message = str(args.get("message", "")).strip()
            when = str(args.get("date_time", "")).strip()
            reminder_id = manager.add_reminder(message, when)
            return json.dumps({"id": reminder_id, "message": message, "date_time": when}, ensure_ascii=False)

        def add_recurring(args):
            message = str(args.get("message", "")).strip()
            schedule = str(args.get("schedule", "")).strip()
            reminder_id = manager.add_recurring_reminder(message, schedule)
            return json.dumps({"id": reminder_id, "message": message, "schedule": schedule}, ensure_ascii=False)

        def cancel_reminder(args):
            reminder_id = str(args.get("id", "")).strip()
            cancelled = bool(manager.cancel_reminder(reminder_id))
            return json.dumps({"id": reminder_id, "cancelled": cancelled}, ensure_ascii=False)

        def pause_reminder(args):
            reminder_id = str(args.get("id", "")).strip()
            paused = bool(manager.pause_reminder(reminder_id))
            return json.dumps({"id": reminder_id, "paused": paused}, ensure_ascii=False)

        def resume_reminder(args):
            reminder_id = str(args.get("id", "")).strip()
            resumed = bool(manager.resume_reminder(reminder_id))
            return json.dumps({"id": reminder_id, "resumed": resumed}, ensure_ascii=False)

        return [
            {
                "name": "list_luna_reminders",
                "description": "List the user's active local LUNA reminders and recurring schedules. Read-only.",
                "params": {}, "risk": "read", "always_confirm": False, "local_only": True,
                "fn": list_reminders,
            },
            {
                "name": "add_luna_reminder",
                "description": "Create a persistent local reminder. date_time must be ISO 8601; ask before saving.",
                "params": {"message": "reminder text", "date_time": "ISO 8601 local/offset datetime, e.g. 2026-12-06T09:00:00+02:00"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": add_reminder,
            },
            {
                "name": "add_luna_recurring_reminder",
                "description": "Create a persistent recurring local reminder. Supports Arabic/English daily, weekdays, weekly, intervals, and five-field cron expressions. Cron examples: 'cron: 0 9 * * 1-5' or 'cron: */15 * * * *'. Ask before saving.",
                "params": {"message": "reminder text", "schedule": "e.g. كل يوم الساعة 9 صباحا | كل أسبوع يوم الاثنين الساعة 8 | كل 30 دقيقة | cron: 0 9 * * 1-5"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": add_recurring,
            },
            {
                "name": "pause_luna_reminder",
                "description": "Pause one active local LUNA reminder without deleting it. Ask before changing saved reminders.",
                "params": {"id": "exact reminder ID returned by list/add"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": pause_reminder,
            },
            {
                "name": "resume_luna_reminder",
                "description": "Resume one paused local LUNA reminder. An overdue reminder will fire on the next reminder check. Ask before changing saved reminders.",
                "params": {"id": "exact reminder ID returned by list/add"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": resume_reminder,
            },
            {
                "name": "cancel_luna_reminder",
                "description": "Cancel one active or paused local LUNA reminder by its exact ID. Ask before changing saved reminders.",
                "params": {"id": "exact reminder ID returned by list/add"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": cancel_reminder,
            },
        ]

    def _specialist_tool_specs(self) -> list[dict[str, Any]]:
        orchestrator = self._agent_orchestrator
        if orchestrator is None:
            return []
        from loky_agents import AGENTS
        role_names = ", ".join(sorted(key for key in AGENTS if key != "verifier"))

        def delegate(args):
            role = str(args.get("role", "")).strip()
            task = str(args.get("task", "")).strip()
            context = str(args.get("context", ""))[:5000]
            if role not in AGENTS or role == "verifier":
                raise ValueError("الدور غير معروف. الأدوار المتاحة: " + role_names)
            if not task or len(task) > 8000:
                raise ValueError("اكتب مهمة من 1 إلى 8000 حرف.")
            answer = orchestrator.run_agent(role, task, context)
            return json.dumps({"agent": role, "label": AGENTS[role].label, "answer": answer}, ensure_ascii=False)

        def council(args):
            task = str(args.get("task", "")).strip()
            context = str(args.get("context", ""))[:5000]
            if not task or len(task) > 8000:
                raise ValueError("اكتب مهمة من 1 إلى 8000 حرف.")
            raw_roles = str(args.get("roles", "")).strip()
            roles = [item.strip() for item in raw_roles.split(",") if item.strip()] if raw_roles else None
            if roles and (len(roles) > 3 or any(role not in AGENTS or role == "verifier" for role in roles)):
                raise ValueError("اختر حتى ثلاثة أدوار صحيحة من قائمة المتخصصين.")
            result = orchestrator.council(task, context, roles=roles)
            return json.dumps(result, ensure_ascii=False, indent=2)[:12000]

        return [
            {
                "name": "delegate_luna_specialist",
                "description": "Delegate a bounded read-only reasoning task to one LUNA specialist. Available roles: " + role_names,
                "params": {"role": "exact specialist key", "task": "task for the specialist", "context": "optional bounded context"},
                "risk": "read", "always_confirm": False, "local_only": False, "fn": delegate,
            },
            {
                "name": "run_luna_agent_council",
                "description": "Ask up to three LUNA specialists to solve a task independently and synthesize a reviewed answer. This consumes model calls and always asks first. Available roles: " + role_names,
                "params": {"task": "task for the council", "context": "optional bounded context", "roles": "optional comma-separated specialist keys, maximum three"},
                "risk": "costly", "always_confirm": True, "local_only": False, "fn": council,
            },
        ]

    def _subagent_tool_specs(self) -> list[dict[str, Any]]:
        manager = self._subagent_manager
        if manager is None:
            return []

        def create_task(args):
            row = manager.create(
                str(args.get("role", "")),
                str(args.get("task", "")),
                str(args.get("context", "")),
            )
            return json.dumps({"created": True, **row}, ensure_ascii=False, indent=2)

        def run_task(args):
            task_id = str(args.get("id", "")).strip()
            result = manager.run(task_id)
            # Result text is sanitized and bounded by the manager before persistence.
            return json.dumps(result, ensure_ascii=False, indent=2)[:14000]

        def list_tasks(args):
            try:
                limit = int(args.get("limit", 30))
            except (TypeError, ValueError):
                raise ValueError("عدد المهام غير صالح.") from None
            return json.dumps(manager.list(limit), ensure_ascii=False, indent=2)

        def get_task(args):
            task_id = str(args.get("id", "")).strip()
            return json.dumps(manager.get(task_id), ensure_ascii=False, indent=2)[:14000]

        def cancel_task(args):
            task_id = str(args.get("id", "")).strip()
            return json.dumps(manager.cancel(task_id), ensure_ascii=False, indent=2)

        return [
            {
                "name": "create_luna_subagent_task",
                "description": "Create a queued, persistent task for one LUNA specialist. This only saves the bounded task; it does not start it. Requires explicit confirmation.",
                "params": {"role": "exact specialist key", "task": "task text (max 8000 chars)", "context": "optional context (max 5000 chars)"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": create_task,
            },
            {
                "name": "run_luna_subagent_task",
                "description": "Explicitly run or resume one queued/failed/interrupted LUNA specialist task through the existing orchestrator. Model use is confirmed first; no background execution or tools are spawned.",
                "params": {"id": "exact task ID returned by create/list"},
                "risk": "costly", "always_confirm": True, "permission": "fs_write", "local_only": False,
                "fn": run_task,
            },
            {
                "name": "list_luna_subagent_tasks",
                "description": "List recent local LUNA specialist tasks and their lifecycle states. Read-only.",
                "params": {"limit": "optional result limit 1-100"},
                "risk": "read", "always_confirm": False, "local_only": True,
                "fn": list_tasks,
            },
            {
                "name": "get_luna_subagent_task",
                "description": "Read one exact local specialist task, including its stored task text and bounded result.",
                "params": {"id": "exact task ID"},
                "risk": "read", "always_confirm": False, "local_only": True,
                "fn": get_task,
            },
            {
                "name": "cancel_luna_subagent_task",
                "description": "Cancel a queued specialist task before it starts. An in-progress model request cannot be force-cancelled by this manager. Requires explicit confirmation.",
                "params": {"id": "exact task ID"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": cancel_task,
            },
        ]

    def _git_worktree_tool_specs(self) -> list[dict[str, Any]]:
        manager = self._git_worktrees
        if manager is None or not manager.available:
            return []

        def create_worktree(args):
            result = manager.create(
                repo_path=str(args.get("repo_path", "") or ""),
                branch_name=str(args.get("branch_name", "") or ""),
                base_ref=str(args.get("base_ref", "HEAD") or "HEAD"),
                label=str(args.get("label", "agent") or "agent"),
            )
            return json.dumps(result, ensure_ascii=False, indent=2)

        def list_worktrees(args):
            rows = manager.list(repo_path=str(args.get("repo_path", "") or ""))
            return json.dumps({"worktrees": rows, "count": len(rows)}, ensure_ascii=False, indent=2)

        def remove_worktree(args):
            result = manager.remove(
                str(args.get("worktree_path", "") or ""),
                repo_path=str(args.get("repo_path", "") or ""),
            )
            return json.dumps(result, ensure_ascii=False, indent=2)

        return [
            {
                "name": "create_agent_worktree",
                "description": (
                    "Create an isolated Git worktree and a new veio-agent/* branch for a coding session. "
                    "The repository must be inside VEIO's configured workspace. This prepares a workspace only: "
                    "it does not run code, merge, push, or delete branches. Always ask the owner first."
                ),
                "params": {
                    "repo_path": "optional repository directory relative to the configured VEIO workspace; defaults to its root",
                    "branch_name": "optional branch suffix; VEIO applies the veio-agent/ prefix",
                    "base_ref": "optional local Git branch/tag/commit; defaults to HEAD",
                    "label": "short label used in an automatically generated branch name",
                },
                "risk": "write",
                "always_confirm": True,
                "permission": "fs_write",
                "local_only": True,
                "fn": create_worktree,
            },
            {
                "name": "list_agent_worktrees",
                "description": "List only VEIO-managed agent worktrees for a repository. Read-only; does not expose other Git worktrees.",
                "params": {
                    "repo_path": "optional repository directory relative to the configured VEIO workspace; defaults to its root"
                },
                "risk": "read",
                "always_confirm": False,
                "local_only": True,
                "fn": list_worktrees,
            },
            {
                "name": "remove_agent_worktree",
                "description": (
                    "Remove one exact VEIO-managed Git worktree by its returned absolute path. "
                    "Requires confirmation. Git is not invoked with --force, dirty worktrees are preserved, "
                    "and the local branch is never deleted."
                ),
                "params": {
                    "worktree_path": "exact absolute worktree_path returned by create_agent_worktree or list_agent_worktrees",
                    "repo_path": "optional repository directory relative to the configured VEIO workspace; defaults to its root",
                },
                "risk": "write",
                "always_confirm": True,
                "permission": "fs_write",
                "local_only": True,
                "fn": remove_worktree,
            },
        ]

    def _team_tool_specs(self) -> list[dict[str, Any]]:
        board = self._team_board
        if board is None:
            return []
        from loky_agents import AGENTS
        from luna_agent_teams import MAX_TEAM_TASKS
        role_names = ", ".join(sorted(key for key in AGENTS if key != "verifier"))

        def create_team(args):
            row = board.create_team(str(args.get("goal", "")))
            return json.dumps(row, ensure_ascii=False, indent=2)

        def plan_team(args):
            """مسار واحد من طلب المستخدم إلى فريق مسودة: تقسيم عبر وكيل التخطيط الموجود.

            لا شيء يُشغَّل هنا: الأداة تبني فريقًا في حالة draft بمهام واعتماديات
            DAG بالبناء، والتنفيذ يبقى خلف run_luna_agent_team وموافقته الصريحة.
            """
            orchestrator = self._agent_orchestrator
            if orchestrator is None:
                raise ValueError("منسق الوكلاء غير متصل؛ لا يمكن التخطيط الآن.")
            goal = str(args.get("goal", "")).strip()
            if not goal or len(goal) > 300:
                raise ValueError("اكتب هدف فريق من 1 إلى 300 حرف.")
            guidance = str(args.get("guidance", "")).strip()[:2000]
            try:
                max_tasks = int(args.get("max_tasks", 4))
            except (TypeError, ValueError):
                max_tasks = 4
            max_tasks = max(2, min(max_tasks, MAX_TEAM_TASKS))
            from loky_cognition import parse_json

            prompt = (
                "قسّم الهدف التالي إلى خطة فريق وكلاء متخصصين.\n"
                f"الهدف: {goal}\n"
                + (f"قيود وتوجيهات من المستخدم: {guidance}\n" if guidance else "")
                + "أعد JSON فقط بالشكل: {\"tasks\": [{\"role\": \"دور من الأدوار المتاحة\", "
                "\"task\": \"وصف مهمة محدد وقابل للتنفيذ مستقل\", \"depends_on\": [أرقام المهام السابقة التي يجب أن تكتمل أولًا، تبدأ من 0]}]}\n"
                f"الأدوار المتاحة: {role_names}. لا تستخدم الدور verifier — فريق المراجعة مستقل تلقائي.\n"
                f"عدد المهام من 2 إلى {max_tasks}، وكل مهمة يجب أن تعتمد فقط على مهام أسبق منها."
            )
            parsed = parse_json(str(orchestrator.run_agent("planner", prompt, "")))
            plan = parsed.get("tasks") if isinstance(parsed, dict) else parsed
            if not isinstance(plan, list) or not plan:
                raise ValueError("لم يُنتج مخطط الفريق خطة صالحة؛ أعد المحاولة أو حدد الهدف أدق.")
            cleaned = []
            for item in plan[:max_tasks]:
                if not isinstance(item, dict):
                    raise ValueError("خطة الفريق تحتوي عنصرًا غير صالح.")
                role = str(item.get("role", "")).strip()
                if role not in AGENTS or role == "verifier":
                    raise ValueError("خطة الفريق تحتوي دورًا غير معروف: " + role)
                task_text = str(item.get("task", "")).strip()
                if not task_text or len(task_text) > 8000:
                    raise ValueError("خطة الفريق تحتوي مهمة فارغة أو أطول من الحد المسموح.")
                deps: list[int] = []
                raw_deps = item.get("depends_on", [])
                if isinstance(raw_deps, list):
                    for dep in raw_deps:
                        try:
                            index = int(dep)
                        except (TypeError, ValueError):
                            continue
                        if 0 <= index < len(cleaned) and index not in deps:
                            deps.append(index)
                cleaned.append({"role": role, "task": task_text, "deps": deps})
            if len(cleaned) < 2:
                raise ValueError("الخطة أقل من مهمتين؛ استخدم delegate_luna_specialist للمهمة الفردية بدلًا من فريق.")
            team = board.create_team(goal)
            created_ids: list[str] = []
            try:
                for entry in cleaned:
                    row = board.add_task(
                        team["id"], entry["role"], entry["task"],
                        depends_on=[created_ids[index] for index in entry["deps"]],
                    )
                    created_ids.append(row["id"])
            except Exception:
                try:
                    board.stop(team["id"])
                except Exception:
                    pass
                raise
            return json.dumps({
                "team": team,
                "tasks": [
                    {"id": task_id, "role": entry["role"], "task": entry["task"][:200],
                     "depends_on": entry["deps"]}
                    for task_id, entry in zip(created_ids, cleaned)
                ],
                "next": "الفريق مسودة؛ لا شيء يعمل قبل run_luna_agent_team بموافقة المستخدم.",
            }, ensure_ascii=False, indent=2)[:12000]

        def add_team_task(args):
            depends_raw = args.get("depends_on")
            depends = [str(item).strip() for item in depends_raw] if isinstance(depends_raw, list) else None
            fork_raw = args.get("fork_history")
            fork = fork_raw if isinstance(fork_raw, list) else None
            entry = board.add_task(
                str(args.get("team_id", "")),
                str(args.get("role", "")),
                str(args.get("task", "")),
                str(args.get("context", "")),
                depends_on=depends,
                fork_history=fork,
            )
            return json.dumps(entry, ensure_ascii=False, indent=2)

        def run_team(args):
            try:
                workers = int(args.get("max_workers", 2))
            except (TypeError, ValueError):
                workers = 2
            return json.dumps(board.run_team(str(args.get("team_id", "")), workers), ensure_ascii=False, indent=2)[:14000]

        def list_teams(args):
            try:
                limit = int(args.get("limit", 30))
            except (TypeError, ValueError):
                raise ValueError("عدد النتائج غير صالح.") from None
            return json.dumps(board.list(limit), ensure_ascii=False, indent=2)

        def stop_team(args):
            return json.dumps(board.stop(str(args.get("team_id", ""))), ensure_ascii=False, indent=2)

        def post_team_message(args):
            message = board.post_message(
                str(args.get("team_id", "")),
                str(args.get("from_role", "luna")),
                str(args.get("to_task_id", "")),
                str(args.get("text", "")),
            )
            return json.dumps(message, ensure_ascii=False, indent=2)

        return [
            {
                "name": "plan_luna_agent_team",
                "description": "Turn one user goal into a draft agent team: the planner specialist decomposes it into bounded tasks with dependencies on a shared team board. Nothing runs until run_luna_agent_team. This consumes one model call and requires explicit confirmation. Available roles: " + role_names,
                "params": {"goal": "user goal (max 300 chars)", "guidance": "optional bounded planning constraints", "max_tasks": "optional 2-12, default 4"},
                "risk": "costly", "always_confirm": True, "local_only": False,
                "fn": plan_team,
            },
            {
                "name": "create_luna_agent_team",
                "description": "Create a shared agent-team board with one bounded goal. Tasks are added separately; nothing runs until run_luna_agent_team. Requires explicit confirmation.",
                "params": {"goal": "team goal (max 300 chars)"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": create_team,
            },
            {
                "name": "add_luna_team_task",
                "description": "Add one specialist task to a team board. depends_on lists earlier team task IDs that must complete first; fork_history (optional list of {role, content} with user/assistant/system roles) attaches a bounded conversation excerpt as context. Requires explicit confirmation.",
                "params": {"team_id": "exact team ID", "role": "exact specialist key", "task": "task text (max 8000 chars)", "context": "optional bounded context", "depends_on": "optional list of earlier task IDs", "fork_history": "optional bounded conversation history"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": add_team_task,
            },
            {
                "name": "run_luna_agent_team",
                "description": "Run a team's dependency graph task by task (bounded parallelism), then a mandatory independent verifier review; the team is not 'completed' without that review. This consumes model calls and requires explicit confirmation.",
                "params": {"team_id": "exact team ID", "max_workers": "optional 1-3"},
                "risk": "costly", "always_confirm": True, "local_only": False,
                "fn": run_team,
            },
            {
                "name": "list_luna_agent_teams",
                "description": "List agent teams with lifecycle states and active ones. Read-only.",
                "params": {"limit": "optional result limit 1-100"},
                "risk": "read", "always_confirm": False, "local_only": True,
                "fn": list_teams,
            },
            {
                "name": "stop_luna_agent_team",
                "description": "Stop a team: cancels its queued tasks and marks it stopped; running model requests cannot be force-cancelled. Requires explicit confirmation.",
                "params": {"team_id": "exact team ID"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": stop_team,
            },
            {
                "name": "post_luna_team_message",
                "description": "Post a bounded message from luna or a specialist role to one task on a team board, visible to that agent's orchestration context. Requires explicit confirmation.",
                "params": {"team_id": "exact team ID", "from_role": "'luna' or specialist key", "to_task_id": "exact team task ID", "text": "message text (max 2000 chars)"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": post_team_message,
            },
        ]

    def _conversation_graph_tool_specs(self) -> list[dict[str, Any]]:
        """فهرس المحادثات والعلاقات بينها: أدوات قراءة وربط/فك ارتباط فوق المفردة الموحدة.

        الربط والفك يمران دائمًا بالموافقة الصريحة؛ الاقتراح والقراءة والأداة الأخيرة
        (آخر قرار) للقراءة فقط — لا شيء هنا يكرر ذاكرة ثانية: نفس CONVERSATION_GRAPH.
        """
        from veio_conversation_graph import CONVERSATION_GRAPH, RELATION_TYPES

        def search_conversations(args):
            try:
                limit = int(args.get("limit", 5))
            except (TypeError, ValueError):
                limit = 5
            return json.dumps(
                CONVERSATION_GRAPH.suggest_links(str(args.get("query", "")), limit),
                ensure_ascii=False, indent=2)

        def conversation_links(args):
            return json.dumps(
                CONVERSATION_GRAPH.neighbors(str(args.get("conversation_id", "")),
                                             str(args.get("relation", ""))),
                ensure_ascii=False, indent=2)

        def latest_decision(args):
            return json.dumps(
                CONVERSATION_GRAPH.latest_decision_chain(str(args.get("conversation_id", ""))),
                ensure_ascii=False, indent=2)

        def link_conversations(args):
            relation = str(args.get("relation", ""))
            if relation not in RELATION_TYPES:
                raise ValueError("نوع العلاقة غير معروف. المتاح: " + ", ".join(sorted(RELATION_TYPES)))
            row = CONVERSATION_GRAPH.link(
                str(args.get("source", "")), str(args.get("target", "")), relation,
                str(args.get("evidence", ""))[:300], created_by="user")
            return json.dumps(row, ensure_ascii=False, indent=2)

        def unlink_conversations(args):
            changed = CONVERSATION_GRAPH.unlink(
                str(args.get("source", "")), str(args.get("target", "")),
                str(args.get("relation", "")))
            return json.dumps({"changed": changed}, ensure_ascii=False)

        def register_conversation(args):
            row = CONVERSATION_GRAPH.register_conversation(
                str(args.get("conversation_id", "")),
                title=str(args.get("title", ""))[:200],
                summary=str(args.get("summary", ""))[:1000],
                project_id=str(args.get("project_id", ""))[:80])
            return json.dumps(row, ensure_ascii=False, indent=2)

        return [
            {
                "name": "search_related_conversations",
                "description": "Search the shared conversation graph for past conversations related to a topic (local keyword scoring on titles/summaries — suggestions, not automatic links). Read-only.",
                "params": {"query": "topic keywords (max 200 chars)", "limit": "optional 1-20, default 5"},
                "risk": "read", "always_confirm": False, "local_only": True,
                "fn": search_conversations,
            },
            {
                "name": "conversation_links",
                "description": "List typed links of one conversation (related_to, continues, same_topic, same_project, references, forked_from, corrects, supersedes, shares_artifact, shares_task) with direction and the other conversation's title. Read-only.",
                "params": {"conversation_id": "exact conversation ID", "relation": "optional relation filter"},
                "risk": "read", "always_confirm": False, "local_only": True,
                "fn": conversation_links,
            },
            {
                "name": "latest_conversation_decision",
                "description": "Walk the supersedes chain for a conversation and return the latest decision plus the chain behind it. Read-only.",
                "params": {"conversation_id": "exact conversation ID"},
                "risk": "read", "always_confirm": False, "local_only": True,
                "fn": latest_decision,
            },
            {
                "name": "link_conversations",
                "description": "Create a typed relation between two conversations with one evidence line. Requires explicit confirmation — manual corrections and user links go here.",
                "params": {"source": "exact conversation ID", "target": "exact conversation ID", "relation": "one of: " + ", ".join(sorted(RELATION_TYPES)), "evidence": "optional evidence (max 300 chars)"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": link_conversations,
            },
            {
                "name": "unlink_conversations",
                "description": "Remove one wrong relation between two conversations. Requires explicit confirmation.",
                "params": {"source": "exact conversation ID", "target": "exact conversation ID", "relation": "relation to remove"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": unlink_conversations,
            },
            {
                "name": "register_conversation_index",
                "description": "Register a conversation in the shared index (title, optional summary and project tag). Requires explicit confirmation.",
                "params": {"conversation_id": "exact conversation ID", "title": "optional bounded title", "summary": "optional bounded summary", "project_id": "optional project tag"},
                "risk": "write", "always_confirm": True, "permission": "fs_write", "local_only": True,
                "fn": register_conversation,
            },
        ]

    def _system_diagnostics_tool_specs(self) -> list[dict[str, Any]]:
        diagnostics = self._system_diagnostics
        if diagnostics is None:
            return []

        def system_health(_args):
            return json.dumps(diagnostics.system_health(), ensure_ascii=False, indent=2)

        def network_interfaces(_args):
            return json.dumps(diagnostics.network_interfaces(), ensure_ascii=False, indent=2)

        def internet_connectivity(_args):
            # The ToolAgent enforces the live user confirmation and central
            # network permission before this fixed-target TCP probe is invoked.
            return json.dumps(
                diagnostics.test_internet_connectivity(),
                ensure_ascii=False,
                indent=2,
            )

        return [
            {
                "name": "luna_system_health",
                "description": "Read-only local system snapshot: CPU, RAM, swap, system drive, uptime, process count, and temperatures only when the platform exposes them. Does not change settings or processes.",
                "params": {},
                "risk": "read",
                "always_confirm": False,
                "local_only": True,
                "fn": system_health,
            },
            {
                "name": "luna_network_interfaces",
                "description": "Read local network-interface link state and byte counters. IP and MAC addresses are intentionally omitted.",
                "params": {},
                "risk": "read",
                "always_confirm": False,
                "local_only": True,
                "fn": network_interfaces,
            },
            {
                "name": "luna_test_internet_connectivity",
                "description": "Perform one user-approved TCP handshake to the fixed Cloudflare endpoint 1.1.1.1:443. Sends no application payload and accepts no arbitrary target.",
                "params": {},
                "risk": "read",
                "always_confirm": True,
                "permission": "network",
                "local_only": False,
                "fn": internet_connectivity,
            },
        ]

    def _windows_sandbox_tool_specs(self) -> list[dict[str, Any]]:
        sandbox = self._windows_sandbox
        if sandbox is None:
            return []

        def status(_args):
            return json.dumps(sandbox.status(), ensure_ascii=False, indent=2)

        def prepare(args):
            workspace = str(args.get("workspace", "")).strip()
            result = sandbox.prepare(workspace)
            result["manual_action_required"] = (
                "افتح ملف .wsb يدويًا بعد مراجعة محتويات input وoutput. "
                "VEIO لم يشغّل Sandbox ولم ينفذ أوامر."
            )
            return json.dumps(result, ensure_ascii=False, indent=2)[:12_000]

        return [
            {
                "name": "windows_sandbox_status",
                "description": "Read-only availability check for Microsoft Windows Sandbox on this Windows device. Does not start a VM.",
                "params": {},
                "risk": "read",
                "always_confirm": False,
                "local_only": True,
                "fn": status,
            },
            {
                "name": "prepare_windows_sandbox_workspace",
                "description": (
                    "Create a sanitized, disposable project snapshot and a .wsb config only. "
                    "The input is mapped read-only and the only writable host mapping is an isolated output folder. "
                    "Networking, clipboard, vGPU, audio/video input and printer redirection are disabled. "
                    "This tool NEVER launches Windows Sandbox or executes commands; the user must open the .wsb manually. "
                    "Requires explicit approval."
                ),
                "params": {
                    "workspace": "Explicit folder path inside the VEIO project or the user's Desktop/Documents/Downloads"
                },
                "risk": "write",
                "always_confirm": True,
                "permission": "fs_write",
                "local_only": True,
                "fn": prepare,
            },
        ]

    def _data_analysis_tool_specs(self) -> list[dict[str, Any]]:
        analyzer = self._data_analyzer
        if analyzer is None:
            return []

        def analyze_csv(args):
            file_path = str(args.get("path", "")).strip()
            try:
                max_rows = int(args.get("max_rows", 5_000))
            except (TypeError, ValueError, OverflowError):
                raise ValueError("حد الصفوف غير صالح.") from None
            result = analyzer.analyze_csv(file_path, max_rows=max_rows)
            return json.dumps(result, ensure_ascii=False, indent=2)[:12_000]

        specs = [{
            "name": "analyze_local_csv",
            "description": (
                "Profile an explicitly user-selected local CSV file within the project, Desktop, "
                "Downloads, Documents, or Pictures folders. Requires explicit privacy_read approval. "
                "Reads at most 8 MB and 10,000 rows and returns aggregate column statistics only; "
                "it never returns source rows or category values and never sends data to an external service."
            ),
            "params": {
                "path": "Explicit local CSV file path within an allowed user data folder",
                "max_rows": "Optional row limit from 1 to 10000; default 5000",
            },
            "risk": "read",
            "always_confirm": True,
            "permission": "privacy_read",
            "local_only": True,
            "fn": analyze_csv,
        }]

        duckdb_analyzer = self._duckdb_analyzer
        if duckdb_analyzer is not None:
            def analyze_local_dataset(args: dict[str, Any]) -> str:
                file_path = str(args.get("path", "")).strip()
                result = duckdb_analyzer.profile_dataset(file_path)
                return json.dumps(result, ensure_ascii=False, indent=2)[:12_000]

            specs.append({
                "name": "analyze_local_dataset_duckdb",
                "description": (
                    "Profile one explicitly selected local CSV, Parquet, JSON, JSONL or NDJSON file "
                    "inside the project, Desktop, Downloads, Documents or Pictures folders. Requires "
                    "explicit privacy_read approval. The file limit is 256 MB and the result contains "
                    "only column metadata and aggregate statistics. No user SQL, source rows, category "
                    "values, remote paths or network access are exposed."
                ),
                "params": {
                    "path": "One explicit local CSV/Parquet/JSON dataset file path within an allowed user data folder"
                },
                "risk": "read",
                "always_confirm": True,
                "permission": "privacy_read",
                "local_only": True,
                "fn": analyze_local_dataset,
            })
        return specs

    def _forecast_tool_specs(self) -> list[dict[str, Any]]:
        def forecast(args: dict[str, Any]) -> str:
            try:
                values = args.get("values")
                if not isinstance(values, list) or not 8 <= len(values) <= 5000:
                    raise ValueError("أرسل قائمة من 8 إلى 5000 قيمة رقمية.")
                from luna_forecasting import StatsForecastAdapter
                result = StatsForecastAdapter().forecast(
                    values,
                    horizon=int(args.get("horizon", 5)),
                    season_length=int(args.get("season_length", 1)),
                    freq=str(args.get("freq", "D")),
                )
                return json.dumps(result, ensure_ascii=False, indent=1, default=str)
            except Exception as exc:
                return "تعذر التوقع الإحصائي (%s): %s" % (type(exc).__name__, str(exc)[:500])

        return [{
            "name": "forecast_time_series",
            "description": (
                "Local-only statistical time-series forecasting. Provide at least 8 numeric historical "
                "values, plus an optional horizon (1-60), season_length, and pandas frequency (D, W, MS, ME, h, min, B, Q, Y). "
                "The result includes AutoARIMA/AutoETS/Naive candidates, an ensemble mean, and intervals when available."
            ),
            "params": {
                "values": "List of 8-5000 numeric historical observations in chronological order",
                "horizon": "1-60 forecast steps; default 5",
                "season_length": "seasonal period; default 1",
                "freq": "D|W|MS|ME|h|min|B|Q|Y; default D",
            },
            "risk": "read",
            "always_confirm": False,
            "local_only": True,
            "fn": forecast,
        }]

    def close(self) -> None:
        """Stop only voice sidecar processes started and owned by this runtime."""
        if self._voice_services is not None:
            self._voice_services.stop_all()

    def tool_specs(self) -> list[dict[str, Any]]:
        specs: list[dict[str, Any]] = [
            {
                "name": "luna_capability_status",
                "description": (
                    "Report which of the 33 reviewed assistant, device, network, data, document, sandbox, security, voice, and optional source integrations are actually "
                    "wired in LUNA, which use LUNA-native adaptations, and which still need setup. "
                    "Never claim an upstream framework is installed merely because its source is present."
                ),
                "params": {"name": "optional framework key or display-name fragment"},
                "risk": "read",
                "always_confirm": False,
                "local_only": True,
                "fn": lambda args: self.status_text(str(args.get("name", ""))),
            }
        ]
        specs.extend(self._system_diagnostics_tool_specs())
        specs.extend(self._data_analysis_tool_specs())
        specs.extend(self._windows_sandbox_tool_specs())
        specs.extend(self._git_worktree_tool_specs())
        specs.extend(self._reminder_tool_specs())
        specs.extend(self._specialist_tool_specs())
        specs.extend(self._subagent_tool_specs())
        specs.extend(self._team_tool_specs())
        specs.extend(self._conversation_graph_tool_specs())
        specs.extend(self._semantic_memory_tool_specs())
        if self._voice_services is not None:
            specs.extend(self._voice_services.tool_specs())
        specs.extend(self._forecast_tool_specs())
        return specs
