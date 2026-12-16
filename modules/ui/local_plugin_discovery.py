# -*- coding: utf-8 -*-
"""اكتشاف الإضافات المحلية في واجهة التكاملات — نظام #25 (extension_marketplace).

يعرض داخل صفحة «التكاملات وMCP» قسم مسح محلي: المستخدم يحدد مجلدات، والمسح
يمر عبر discover_local_plugins في loky_plugin_runtime (نفس الحارس المسبق:
بلا شبكة، بلا تنزيل، بلا تنفيذ — معاينة جاهزة فقط، والغير صالح يرجع بسبب
صريح). التثبيت والتنفيذ يبقيان خلف بواباتهما الموجودة ولا يمسّهما هذا القسم.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.ui.i18n import active_language, translate_text

from PySide6.QtWidgets import (QLabel, QLineEdit, QPushButton, QVBoxLayout,
                               QWidget)

def _tr(value: str) -> str:
    return translate_text(value, active_language())


DEFAULT_PLUGINS_ROOT = Path(__file__).resolve().parents[2] / "lok_data" / "wasm_plugins"


def scan_local_plugin_folders(search_folders, *, runtime: Any = None,
                              plugins_root: Path | None = None,
                              sandbox_module: Any = None) -> dict[str, Any]:
    """مسح محلي مضبوط عبر WasmPluginRuntime.discover_local_plugins — بلا شبكة.

    search_folders: قائمة مسارات نصية؛ أي غير قائمة يمرر كما هو ليرفضه
    الحارس المركزي برسالته الصريحة. بلا runtime يُبنى مؤقتًا فوق plugins_root.
    """
    from loky_plugin_runtime import WasmPluginRuntime  # sys.path يتضمن modules/core في main
    folders = search_folders if isinstance(search_folders, list) else list(search_folders or [])
    if runtime is None:
        runtime = WasmPluginRuntime(plugins_root or DEFAULT_PLUGINS_ROOT, sandbox_module=sandbox_module)
    return runtime.discover_local_plugins(folders)


def format_discovery(result: dict[str, Any]) -> str:
    """نص عربي مضغوط لنتيجة المسح — لعرضه في اللوحة مباشرة."""
    if not isinstance(result, dict):
        return _tr("نتيجة مسح غير صالحة.")
    discovered = result.get("discovered") or []
    skipped = result.get("skipped") or []
    lines: list[str] = []
    if not discovered and not skipped:
        return _tr("لم يُعثر على إضافات محلية في المجلدات المحددة.")
    for item in discovered[:50]:
        lines.append(
            f"• {item.get('id', '')} — {item.get('name', '')} "
            + _tr("الإصدار ") + str(item.get("version", ""))
            + f" ({item.get('path', '')}) — " + _tr("جاهزة للمعاينة قبل أي تثبيت.")
        )
    for item in skipped[:50]:
        lines.append("• " + _tr("تخطي ") + str(item.get("path", ""))
                     + _tr(" — السبب: ") + _tr(str(item.get("reason", ""))))
    if len(discovered) > 50 or len(skipped) > 50:
        lines.append(_tr("… وغيرها (المكتشف: ") + str(len(discovered))
                     + _tr("، المتخطى: ") + str(len(skipped)) + ").")
    lines.append(_tr("المعاينة لا تثبّت ولا تنفّذ شيئًا؛ التثبيت يبقى خلف البوابات المركزية الموجودة."))
    return "\n".join(lines)


def parse_folders_input(text: str) -> list[str]:
    """تحويل نص المستخدم إلى قائمة مجلدات: فاصل «؛» أو «;» أو سطر جديد."""
    raw = str(text or "").replace("\r", "\n").replace("؛", "\n").replace(";", "\n")
    seen: set[str] = set()
    folders: list[str] = []
    for part in raw.split("\n"):
        value = part.strip().strip('"')
        if value and value not in seen:
            seen.add(value)
            folders.append(value)
    return folders


def build_local_plugin_discovery_section(parent: QWidget | None = None) -> QWidget:
    """قسم «اكتشاف الإضافات محليًا» داخل صفحة التكاملات — بلا أي خدمة خارجية."""
    section = QWidget(parent)
    section.setObjectName("localPluginDiscoverySection")
    layout = QVBoxLayout(section)
    layout.setContentsMargins(8, 8, 8, 8)

    hint = QLabel(_tr(
        "اكتشاف الإضافات المحلية: حدّد مجلدات (فاصل «؛» أو سطر جديد) وامسح محليًا. المسح بلا شبكة ولا تنزيل ولا تنفيذ — يجمع معاينات جاهزة فقط."
    ))
    hint.setObjectName("workspaceCardHint")
    hint.setWordWrap(True)
    layout.addWidget(hint)

    folders_input = QLineEdit(section)
    folders_input.setObjectName("localPluginFoldersInput")
    folders_input.setPlaceholderText(
        "C:\\path\\to\\plugins; D:\\other\\folder"
        if active_language() == "en"
        else "C:\\path\\to\\plugins؛ D:\\other\\folder"
    )
    layout.addWidget(folders_input)

    result_label = QLabel("", section)
    result_label.setObjectName("integrationsResult")
    result_label.setWordWrap(True)
    layout.addWidget(result_label)

    def _scan_now() -> str:
        folders = parse_folders_input(folders_input.text())
        if not folders:
            result_label.setText(_tr("أدخل مجلدًا واحدًا على الأقل للمسح المحلي."))
            return result_label.text()
        result_label.setText(_tr("جارٍ المسح المحلي…"))
        try:
            result = scan_local_plugin_folders(folders)
            result_label.setText(format_discovery(result))
        except Exception as exc:  # الحارس المركزي يرفض برسالة صريحة — نعرضها كما هي
            result_label.setText(_tr("فشل المسح المحلي: ") + f"{type(exc).__name__}: {exc}")
        return result_label.text()

    scan_button = QPushButton(_tr("مسح محلي (بلا شبكة)"), section)
    scan_button.setObjectName("localPluginScanButton")
    scan_button.clicked.connect(lambda checked=False: _scan_now())
    layout.addWidget(scan_button)

    section._scan_now = _scan_now  # noqa: SLF001 — نقطة وصول للاختبارات
    return section


__all__ = [
    "DEFAULT_PLUGINS_ROOT", "scan_local_plugin_folders", "format_discovery",
    "parse_folders_input", "build_local_plugin_discovery_section",
]
