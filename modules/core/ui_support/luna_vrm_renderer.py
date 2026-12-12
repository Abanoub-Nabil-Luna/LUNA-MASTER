"""Optional local VRM renderer for LUNA.

The renderer is intentionally lazy-loaded. VEIO continues to use the lightweight
Qt painter avatar unless a user imports a valid VRM model and the local, bundled
Three.js viewer has been built. No model or rendering data is sent over a network.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths, QTimer, QUrl, Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget


class AvatarModelError(ValueError):
    """A selected human avatar model is missing, unsafe, or not a supported VRM."""


@dataclass(frozen=True)
class VrmModelInfo:
    path: str
    file_name: str
    title: str
    author: str
    spec_version: str
    file_size: int
    license_name: str
    license_url: str
    other_license_url: str
    copyright_information: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _user_app_data_location() -> str:
    """Return the per-user app-data root used when the install folder is read-only."""
    return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)


class LunaAvatarModelStore:
    """Private, local storage for the user's own LUNA VRM model."""

    MAX_MODEL_BYTES = 100 * 1024 * 1024
    MAX_JSON_CHUNK_BYTES = 12 * 1024 * 1024
    MODEL_NAME = "luna_avatar.vrm"

    def __init__(self, base_dir: str | Path):
        preferred_root = Path(base_dir).expanduser().resolve() / "lok_data" / "avatar_models"
        try:
            preferred_root.mkdir(parents=True, exist_ok=True)
            # mkdir(exist_ok=True) can succeed for an existing read-only folder.
            # Probe actual write access before selecting it as persistent storage.
            with tempfile.NamedTemporaryFile(prefix=".veio-avatar-write-", dir=preferred_root):
                pass
            self.root = preferred_root
        except OSError:
            # Installed builds may live under Program Files or another read-only
            # directory. Keep the model private under the per-user app-data folder.
            app_data = _user_app_data_location()
            if not app_data:
                app_data = str(Path.home() / "AppData" / "Local" / "VEIO")
            self.root = Path(app_data).expanduser().resolve() / "lok_data" / "avatar_models"
            self.root.mkdir(parents=True, exist_ok=True)
        self.model_path = self.root / self.MODEL_NAME
        self.metadata_path = self.root / "luna_avatar.json"
        self.library_root = self.root / "library"
        self.library_root.mkdir(parents=True, exist_ok=True)
        self.library_index_path = self.root / "library.json"

    @staticmethod
    def validate(path: str | Path) -> VrmModelInfo:
        """Validate a single-file VRM 0.x/1.0 GLB without loading textures into RAM."""
        source = Path(path).expanduser().resolve()
        if source.suffix.lower() != ".vrm":
            raise AvatarModelError("اختَر ملف VRM بامتداد .vrm، وليس صورة أو ملف GLB عام.")
        if not source.is_file():
            raise AvatarModelError("ملف شخصية LUNA غير موجود.")
        try:
            size = source.stat().st_size
        except OSError as error:
            raise AvatarModelError(f"تعذر قراءة ملف الشخصية: {error}") from None
        if size < 32:
            raise AvatarModelError("ملف VRM صغير جدًا أو تالف.")
        if size > LunaAvatarModelStore.MAX_MODEL_BYTES:
            raise AvatarModelError("حجم النموذج يتجاوز 100 MB. اختر نسخة محسّنة وخفيفة لجهازك.")

        try:
            with source.open("rb") as stream:
                header = stream.read(12)
                if len(header) != 12:
                    raise AvatarModelError("ترويسة GLB غير مكتملة.")
                magic, version, declared_length = struct.unpack("<4sII", header)
                if magic != b"glTF" or version != 2:
                    raise AvatarModelError("الملف ليس GLB 2.0 صالحًا كما تتطلب ملفات VRM الحديثة.")
                if declared_length != size:
                    raise AvatarModelError("طول ملف VRM لا يطابق الترويسة؛ الملف قد يكون تالفًا.")
                chunk_header = stream.read(8)
                if len(chunk_header) != 8:
                    raise AvatarModelError("كتلة بيانات VRM غير مكتملة.")
                json_length, json_type = struct.unpack("<II", chunk_header)
                if json_type != 0x4E4F534A:
                    raise AvatarModelError("كتلة JSON الأساسية مفقودة من ملف VRM.")
                if json_length <= 0 or json_length > LunaAvatarModelStore.MAX_JSON_CHUNK_BYTES:
                    raise AvatarModelError("كتلة JSON في النموذج أكبر من الحد المسموح.")
                raw_json = stream.read(json_length)
                if len(raw_json) != json_length:
                    raise AvatarModelError("تعذر قراءة بيانات تعريف نموذج VRM كاملة.")
            document = json.loads(raw_json.decode("utf-8").rstrip("\x00 \t\r\n"))
        except AvatarModelError:
            raise
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, struct.error) as error:
            raise AvatarModelError(f"تعذر تحليل ملف VRM: {type(error).__name__}.") from None

        asset = document.get("asset") if isinstance(document, dict) else None
        asset = asset if isinstance(asset, dict) else {}
        if asset.get("version") != "2.0":
            raise AvatarModelError("ملف GLB لا يعلن إصدار glTF 2.0 المطلوب لملفات VRM.")

        extensions = document.get("extensions") if isinstance(document, dict) else None
        extensions = extensions if isinstance(extensions, dict) else {}
        vrmc = extensions.get("VRMC_vrm")
        legacy = extensions.get("VRM")
        if not isinstance(vrmc, dict) and not isinstance(legacy, dict):
            raise AvatarModelError("الملف GLB لكنه لا يحتوي على تعريف شخصية VRM 0.x أو VRM 1.0.")
        vrm_extension = vrmc if isinstance(vrmc, dict) else legacy
        humanoid = vrm_extension.get("humanoid")
        if not isinstance(humanoid, dict):
            raise AvatarModelError("نموذج VRM لا يحتوي على هيكل Humanoid المطلوب لتحريك الشخصية.")
        human_bones = humanoid.get("humanBones")
        gltf_nodes = document.get("nodes")
        gltf_nodes = gltf_nodes if isinstance(gltf_nodes, list) else []

        def has_valid_node(record: Any) -> bool:
            if not isinstance(record, dict):
                return False
            node_index = record.get("node")
            return (
                type(node_index) is int
                and 0 <= node_index < len(gltf_nodes)
            )

        if isinstance(vrmc, dict):
            # VRM 1.0 stores named bones in an object keyed by the human-bone name.
            usable_bones = {
                name for name, record in human_bones.items()
                if has_valid_node(record)
            } if isinstance(human_bones, dict) else set()
        else:
            # VRM 0.x stores the same mapping as an array of {bone, node} records.
            usable_bones = {
                str(item.get("bone"))
                for item in human_bones
                if isinstance(item, dict) and item.get("bone") and has_valid_node(item)
            } if isinstance(human_bones, list) else set()
        if not {"hips", "head"}.issubset(usable_bones):
            raise AvatarModelError(
                "هيكل LUNA غير مكتمل: يلزم وجود عظام hips وhead مع مراجع عقد GLB صالحة."
            )

        # A .vrm file should be self-contained. Reject external resource URLs so
        # the WebEngine viewer never needs network access or arbitrary file fetches.
        for section in ("buffers", "images"):
            items = document.get(section, [])
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                uri = item.get("uri")
                if uri and not str(uri).startswith("data:"):
                    raise AvatarModelError("النموذج يشير إلى ملف خارجي. صدّره كملف VRM واحد مكتمل قبل استيراده.")

        meta = vrm_extension.get("meta", {})
        meta = meta if isinstance(meta, dict) else {}
        version_name = str(vrm_extension.get("specVersion") or ("0.x" if legacy else "1.0"))
        return VrmModelInfo(
            path=str(source),
            file_name=source.name,
            title=str(meta.get("name") or meta.get("title") or source.stem)[:120],
            author=str(meta.get("authors", meta.get("author", "")))[:120],
            spec_version=version_name[:16],
            file_size=size,
            license_name=str(meta.get("licenseName") or "")[:120],
            license_url=str(meta.get("licenseUrl") or "")[:500],
            other_license_url=str(meta.get("otherLicenseUrl") or "")[:500],
            copyright_information=str(meta.get("copyrightInformation") or "")[:500],
        )

    @staticmethod
    def _file_sha256(path: str | Path) -> str:
        digest = hashlib.sha256()
        with Path(path).open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _read_library_index(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.library_index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, dict) or data.get("version") != 1:
            return []
        entries = data.get("models")
        if not isinstance(entries, list):
            return []
        valid: list[dict[str, Any]] = []
        seen: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            model_id = str(entry.get("id") or "").strip().lower()
            file_name = str(entry.get("file_name") or "").strip()
            if (
                not re.fullmatch(r"[a-f0-9]{64}", model_id)
                or file_name != f"{model_id}.vrm"
                or model_id in seen
            ):
                continue
            seen.add(model_id)
            valid.append({
                "id": model_id,
                "file_name": file_name,
                "source_file_name": str(entry.get("source_file_name") or "")[:180],
            })
        return valid

    def _write_library_index(self, entries: list[dict[str, Any]]) -> None:
        payload = {"version": 1, "models": entries}
        temporary = self.library_index_path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary, self.library_index_path)

    def list_library_models(self) -> list[dict[str, Any]]:
        """Return validated, local-only VRM library entries without loading textures."""
        active_metadata: dict[str, Any] = {}
        try:
            active_metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            active_metadata = {}
        if not isinstance(active_metadata, dict):
            active_metadata = {}
        active_id = str(active_metadata.get("library_id") or "")
        result: list[dict[str, Any]] = []
        for entry in self._read_library_index():
            path = self.library_root / entry["file_name"]
            if not path.is_file():
                continue
            try:
                info = self.validate(path)
            except AvatarModelError:
                continue
            result.append({
                "id": entry["id"],
                "title": info.title,
                "author": info.author,
                "file_name": entry["source_file_name"] or info.file_name,
                "spec_version": info.spec_version,
                "file_size": info.file_size,
                "license_name": info.license_name,
                "license_url": info.license_url,
                "active": entry["id"] == active_id,
            })
        result.sort(key=lambda item: (not item["active"], item["title"].casefold(), item["id"]))
        return result

    def _activate_library_model(self, model_id: str) -> VrmModelInfo:
        key = str(model_id or "").strip().lower()
        if not re.fullmatch(r"[a-f0-9]{64}", key):
            raise AvatarModelError("معرّف شخصية المكتبة غير صالح.")
        entries = {entry["id"]: entry for entry in self._read_library_index()}
        entry = entries.get(key)
        if entry is None:
            raise AvatarModelError("الشخصية غير موجودة في مكتبة LUNA المحلية.")
        source = self.library_root / entry["file_name"]
        info = self.validate(source)
        temporary = self.model_path.with_name("luna_avatar.tmp.vrm")
        try:
            shutil.copyfile(source, temporary)
            self.validate(temporary)
            os.replace(temporary, self.model_path)
        except (OSError, AvatarModelError) as error:
            temporary.unlink(missing_ok=True)
            if isinstance(error, AvatarModelError):
                raise
            raise AvatarModelError(f"تعذر تفعيل شخصية المكتبة: {error}") from None
        saved = self.validate(self.model_path)
        metadata = {
            **saved.to_dict(),
            "source_file_name": entry["source_file_name"] or info.file_name,
            "library_id": key,
            "storage": "local-only",
            "library": "vrm-model-library",
            "renderer": "three-vrm",
        }
        temporary_metadata = self.metadata_path.with_suffix(".json.tmp")
        temporary_metadata.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary_metadata, self.metadata_path)
        return saved

    def select_library_model(self, model_id: str) -> VrmModelInfo:
        """Activate an existing model from the private local VRM library."""
        return self._activate_library_model(model_id)

    def remove_library_model(self, model_id: str) -> bool:
        """Remove one local library entry; never remove the currently active model."""
        key = str(model_id or "").strip().lower()
        if not re.fullmatch(r"[a-f0-9]{64}", key):
            return False
        active_metadata: dict[str, Any] = {}
        try:
            active_metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            active_metadata = {}
        if not isinstance(active_metadata, dict):
            active_metadata = {}
        if str(active_metadata.get("library_id") or "") == key:
            return False
        entries = self._read_library_index()
        kept = [entry for entry in entries if entry["id"] != key]
        if len(kept) == len(entries):
            return False
        self._write_library_index(kept)
        (self.library_root / f"{key}.vrm").unlink(missing_ok=True)
        return True

    def import_model(self, source: str | Path) -> VrmModelInfo:
        """Validate, add to the local multi-model library, and activate the import."""
        info = self.validate(source)
        model_id = self._file_sha256(info.path)
        library_file_name = f"{model_id}.vrm"
        library_target = self.library_root / library_file_name
        if not library_target.is_file():
            temporary_library = self.library_root / f".{model_id}.tmp.vrm"
            try:
                shutil.copyfile(info.path, temporary_library)
                self.validate(temporary_library)
                if self._file_sha256(temporary_library) != model_id:
                    raise AvatarModelError("تغير ملف الشخصية أثناء الاستيراد؛ لم تتم إضافته إلى المكتبة.")
                os.replace(temporary_library, library_target)
            except (OSError, AvatarModelError) as error:
                temporary_library.unlink(missing_ok=True)
                if isinstance(error, AvatarModelError):
                    raise
                raise AvatarModelError(f"تعذر إضافة الموديل إلى مكتبة LUNA: {error}") from None

        entries = self._read_library_index()
        if not any(entry["id"] == model_id for entry in entries):
            entries.append({
                "id": model_id,
                "file_name": library_file_name,
                "source_file_name": info.file_name[:180],
            })
            self._write_library_index(entries)
        return self._activate_library_model(model_id)

    def current_model(self) -> VrmModelInfo | None:
        if not self.model_path.is_file():
            return None
        try:
            return self.validate(self.model_path)
        except AvatarModelError:
            return None

    def remove_model(self) -> None:
        self.model_path.unlink(missing_ok=True)
        self.metadata_path.unlink(missing_ok=True)


class LunaVrmRenderer(QWidget):
    """Local-only QWebEngine host for a bundled Three.js / three-vrm viewer."""

    statusChanged = Signal(str)
    contextMenuRequested = Signal()

    FRAME_INTERVAL_MS = 33  # ~30fps bridge; the JS renderer uses the same cap.

    def __init__(self, base_dir: str | Path, parent: QWidget | None = None):
        super().__init__(parent)
        try:
            from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
            from PySide6.QtWebEngineWidgets import QWebEngineView
        except Exception as error:
            raise RuntimeError("PySide6 QtWebEngine غير متاح في هذا التثبيت.") from error

        self._project_root = Path(base_dir).expanduser().resolve()
        self._assets_dir = self._project_root / "assets" / "luna_avatar"
        self._index_file = self._assets_dir / "index.html"
        self._bundle_file = self._assets_dir / "viewer.bundle.js"
        if not self._index_file.is_file() or not self._bundle_file.is_file():
            raise RuntimeError(
                "عارض VRM لم يُبنَ بعد. شغّل tools\\build_luna_vrm_viewer.bat مرة واحدة."
            )

        self._frame: dict[str, Any] = {}
        self._model_path: str | None = None
        self._model_revision = 0
        self._page_ready = False
        self._active = True
        self.setObjectName("lunaVrmRenderer")
        self.setMinimumSize(260, 320)

        class LocalOnlyPage(QWebEnginePage):
            def acceptNavigationRequest(page_self, url, navigation_type, is_main_frame):
                del page_self, navigation_type
                # Only the bundled viewer document can navigate. VRM data is
                # fetched locally by GLTFLoader, never navigated as a page.
                if not is_main_frame:
                    return False
                if url.scheme() == "about":
                    return url.toString() == "about:blank"
                if url.scheme() != "file":
                    return False
                return Path(url.toLocalFile()).resolve() == self._index_file.resolve()

        class LocalAvatarWebView(QWebEngineView):
            contextMenuRequested = Signal()

            def contextMenuEvent(view_self, event):
                event.accept()
                view_self.contextMenuRequested.emit()

        self._view = LocalAvatarWebView(self)
        self._view.setObjectName("lunaVrmWebView")
        self._view.contextMenuRequested.connect(self.contextMenuRequested.emit)
        self._view.setAcceptDrops(False)
        self._profile = None
        self._page = LocalOnlyPage(self._view)
        self._view.setPage(self._page)
        settings = self._view.settings()
        attributes = QWebEngineSettings.WebAttribute
        for name, value in (
            ("JavascriptEnabled", True),
            ("JavascriptCanOpenWindows", False),
            ("JavascriptCanAccessClipboard", False),
            ("LocalContentCanAccessFileUrls", True),
            ("LocalContentCanAccessRemoteUrls", False),
            ("PluginsEnabled", False),
            ("FullScreenSupportEnabled", False),
            ("WebGLEnabled", True),
        ):
            attribute = getattr(attributes, name, None)
            if attribute is not None:
                settings.setAttribute(attribute, value)
        self._view.setStyleSheet("background: transparent; border: 0;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._view)
        self._view.loadFinished.connect(self._on_load_finished)
        self._page.titleChanged.connect(self._on_page_title_changed)
        self._view.load(QUrl.fromLocalFile(str(self._index_file)))

        self._frame_timer = QTimer(self)
        self._frame_timer.setInterval(self.FRAME_INTERVAL_MS)
        self._frame_timer.timeout.connect(self._send_frame)
        self._frame_timer.start()

    @staticmethod
    def is_available(base_dir: str | Path) -> tuple[bool, str]:
        root = Path(base_dir).expanduser().resolve()
        assets = root / "assets" / "luna_avatar"
        if not (assets / "index.html").is_file() or not (assets / "viewer.bundle.js").is_file():
            return False, "ملفات عارض 3D غير مبنية بعد."
        try:
            from PySide6.QtWebEngineWidgets import QWebEngineView  # noqa: F401
        except Exception:
            return False, "QtWebEngine غير متاح في تثبيت PySide6 الحالي."
        return True, "جاهز"

    def _on_page_title_changed(self, title: str) -> None:
        prefix = "VEIO-LUNA-AVATAR:"
        if not str(title).startswith(prefix):
            return
        payload = str(title)[len(prefix):]
        status, separator, message = payload.partition(":")
        if not separator:
            return
        if status == "error":
            self.statusChanged.emit("تعذر عرض شخصية LUNA: " + message)
        elif message:
            self.statusChanged.emit(message)

    def _on_load_finished(self, ok: bool) -> None:
        self._page_ready = bool(ok)
        if not ok:
            self.statusChanged.emit("تعذر فتح واجهة عارض LUNA المحلية.")
            return
        self.statusChanged.emit("تم تشغيل عارض LUNA المحلي.")
        active = "true" if self._active else "false"
        self._view.page().runJavaScript(
            "if (window.veioLunaAvatar) { window.veioLunaAvatar.setActive(" + active + "); }"
        )
        if self._model_path:
            self.set_model(self._model_path)

    def set_model(self, model_path: str | Path) -> None:
        info = LunaAvatarModelStore.validate(model_path)
        self._model_path = info.path
        if not self._page_ready:
            return
        self._model_revision += 1
        model_url = QUrl.fromLocalFile(info.path)
        # The stored file name is intentionally stable. A revision query avoids
        # stale local-file cache entries when replacing the user's avatar.
        model_url.setQuery(f"veio_revision={self._model_revision}")
        url = model_url.toString(QUrl.ComponentFormattingOption.FullyEncoded)
        argument = json.dumps(url, ensure_ascii=True)
        revision = str(self._model_revision)
        self._view.page().runJavaScript(
            "if (window.veioLunaAvatar) { window.veioLunaAvatar.loadModel("
            + argument + ", " + revision + "); }"
        )

    def clear_model(self) -> None:
        """Unload the current VRM and invalidate pending loads, releasing GPU resources."""
        self._model_path = None
        self._model_revision += 1
        if self._page_ready:
            self._view.page().runJavaScript(
                "if (window.veioLunaAvatar) { window.veioLunaAvatar.clearModel(); }"
            )

    def set_frame(self, frame: dict[str, Any]) -> None:
        self._frame = frame if isinstance(frame, dict) else {}

    def set_active(self, active: bool) -> None:
        self._active = bool(active)
        if self._active:
            if not self._frame_timer.isActive():
                self._frame_timer.start()
        else:
            self._frame_timer.stop()
        if self._page_ready:
            value = "true" if self._active else "false"
            self._view.page().runJavaScript(
                "if (window.veioLunaAvatar) { window.veioLunaAvatar.setActive(" + value + "); }"
            )

    def _send_frame(self) -> None:
        if not self._active or not self._page_ready or not self._frame or not self.isVisible():
            return
        try:
            payload = json.dumps(self._frame, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        except (TypeError, ValueError):
            return
        self._view.page().runJavaScript(
            "if (window.veioLunaAvatar) { window.veioLunaAvatar.setFrame(" + payload + "); }"
        )

    def contextMenuEvent(self, event) -> None:  # noqa: N802 - Qt override
        event.accept()
        self.contextMenuRequested.emit()

    def stop(self) -> None:
        self.set_active(False)
        try:
            self._view.stop()
        except Exception:
            pass


__all__ = [
    "AvatarModelError",
    "LunaAvatarModelStore",
    "LunaVrmRenderer",
    "VrmModelInfo",
]
