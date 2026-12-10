"""Optional local VRM renderer for LUNA.

The renderer is intentionally lazy-loaded. VEIO continues to use the lightweight
Qt painter avatar unless a user imports a valid VRM model and the local, bundled
Three.js viewer has been built. No model or rendering data is sent over a network.
"""
from __future__ import annotations

import json
import os
import shutil
import struct
import tempfile
from dataclasses import asdict, dataclass, field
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
    facial_controls: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)



_VRM1_FACIAL_PRESETS = {
    "lip_sync": ("aa", "ih", "ou", "ee", "oh"),
    "blink": ("blink", "blinkLeft", "blinkRight"),
    "gaze": ("lookUp", "lookDown", "lookLeft", "lookRight"),
    "emotion": ("happy", "angry", "sad", "relaxed", "surprised"),
}
_VRM0_FACIAL_PRESETS = {
    "lip_sync": {"A": "aa", "I": "ih", "U": "ou", "E": "ee", "O": "oh"},
    "blink": {"Blink": "blink", "Blink_L": "blinkLeft", "Blink_R": "blinkRight"},
    "gaze": {
        "LookUp": "lookUp",
        "LookDown": "lookDown",
        "LookLeft": "lookLeft",
        "LookRight": "lookRight",
    },
    "emotion": {
        "Joy": "happy",
        "Angry": "angry",
        "Sorrow": "sad",
        "Fun": "relaxed",
        "Surprised": "surprised",
    },
}


def _valid_morph_weight(record: Any) -> bool:
    if not isinstance(record, dict):
        return False
    raw_weight = record.get("weight")
    if isinstance(raw_weight, bool):
        return False
    try:
        weight = float(raw_weight)
    except (TypeError, ValueError, OverflowError):
        return False
    return math.isfinite(weight) and weight > 0.0


def _primitive_has_morph_target(
    primitive: Any,
    morph_index: int,
    accessors: list[Any],
) -> bool:
    if not isinstance(primitive, dict):
        return False
    targets = primitive.get("targets")
    if not isinstance(targets, list) or not 0 <= morph_index < len(targets):
        return False
    target = targets[morph_index]
    if not isinstance(target, dict):
        return False
    # glTF morph targets deform POSITION, NORMAL and/or TANGENT accessors.
    # An empty dictionary or an out-of-range accessor is only a placeholder.
    for semantic in ("POSITION", "NORMAL", "TANGENT"):
        accessor_index = target.get(semantic)
        if (
            type(accessor_index) is int
            and 0 <= accessor_index < len(accessors)
            and isinstance(accessors[accessor_index], dict)
        ):
            return True
    return False


def _has_vrm1_morph_binding(
    binding: Any,
    nodes: list[Any],
    meshes: list[Any],
    accessors: list[Any],
) -> bool:
    if not isinstance(binding, dict) or not _valid_morph_weight(binding):
        return False
    node_index = binding.get("node")
    morph_index = binding.get("index")
    if type(node_index) is not int or type(morph_index) is not int or morph_index < 0:
        return False
    if not 0 <= node_index < len(nodes):
        return False
    node = nodes[node_index]
    if not isinstance(node, dict):
        return False
    mesh_index = node.get("mesh")
    if type(mesh_index) is not int or not 0 <= mesh_index < len(meshes):
        return False
    mesh = meshes[mesh_index]
    primitives = mesh.get("primitives") if isinstance(mesh, dict) else None
    if not isinstance(primitives, list):
        return False
    return any(
        _primitive_has_morph_target(primitive, morph_index, accessors)
        for primitive in primitives
    )


def _has_vrm0_morph_binding(
    binding: Any,
    meshes: list[Any],
    accessors: list[Any],
) -> bool:
    if not isinstance(binding, dict) or not _valid_morph_weight(binding):
        return False
    mesh_index = binding.get("mesh")
    morph_index = binding.get("index")
    if type(mesh_index) is not int or type(morph_index) is not int:
        return False
    if not 0 <= mesh_index < len(meshes) or morph_index < 0:
        return False
    mesh = meshes[mesh_index]
    primitives = mesh.get("primitives") if isinstance(mesh, dict) else None
    if not isinstance(primitives, list):
        return False
    return any(
        _primitive_has_morph_target(primitive, morph_index, accessors)
        for primitive in primitives
    )


def analyze_vrm_facial_controls(document: dict[str, Any], vrm_version: str) -> dict[str, Any]:
    """Report real, bound VRM facial controls without making them an import requirement.

    VRM 1.0 expressions reference morph targets through node + index. VRM 0.x
    blendshape binds reference mesh + index. A preset name without at least one
    valid, non-zero morph-target binding is reported as declared-but-unbound.
    Material-only expressions are intentionally not counted as facial morphs.
    """
    extensions = document.get("extensions") if isinstance(document, dict) else {}
    extensions = extensions if isinstance(extensions, dict) else {}
    nodes = document.get("nodes") if isinstance(document.get("nodes"), list) else []
    meshes = document.get("meshes") if isinstance(document.get("meshes"), list) else []
    accessors = document.get("accessors") if isinstance(document.get("accessors"), list) else []

    supported = {group: set() for group in _VRM1_FACIAL_PRESETS}
    declared = {group: set() for group in _VRM1_FACIAL_PRESETS}
    custom_supported = 0
    look_at_mode = "none"

    vrmc = extensions.get("VRMC_vrm")
    if isinstance(vrmc, dict):
        expressions = vrmc.get("expressions")
        expressions = expressions if isinstance(expressions, dict) else {}
        presets = expressions.get("preset")
        presets = presets if isinstance(presets, dict) else {}
        custom = expressions.get("custom")
        custom = custom if isinstance(custom, dict) else {}

        for group, names in _VRM1_FACIAL_PRESETS.items():
            for name in names:
                if name not in presets:
                    continue
                declared[group].add(name)
                expression = presets.get(name)
                binds = expression.get("morphTargetBinds") if isinstance(expression, dict) else None
                if isinstance(binds, list) and any(
                    _has_vrm1_morph_binding(bind, nodes, meshes, accessors) for bind in binds
                ):
                    supported[group].add(name)

        for expression in custom.values():
            binds = expression.get("morphTargetBinds") if isinstance(expression, dict) else None
            if isinstance(binds, list) and any(
                _has_vrm1_morph_binding(bind, nodes, meshes) for bind in binds
            ):
                custom_supported += 1

        look_at = vrmc.get("lookAt")
        if isinstance(look_at, dict) and look_at.get("type") in {"bone", "expression"}:
            look_at_mode = str(look_at.get("type"))

    else:
        legacy = extensions.get("VRM")
        legacy = legacy if isinstance(legacy, dict) else {}
        blend_master = legacy.get("blendShapeMaster")
        blend_master = blend_master if isinstance(blend_master, dict) else {}
        groups = blend_master.get("blendShapeGroups")
        groups = groups if isinstance(groups, list) else []

        reverse_maps = {
            group: {preset_name: standard_name for preset_name, standard_name in mapping.items()}
            for group, mapping in _VRM0_FACIAL_PRESETS.items()
        }
        known_legacy_names = {
            preset_name for mapping in _VRM0_FACIAL_PRESETS.values() for preset_name in mapping
        }
        for blend_group in groups:
            if not isinstance(blend_group, dict):
                continue
            preset_name = str(blend_group.get("presetName") or "")
            standard_group = next(
                (
                    group for group, mapping in reverse_maps.items()
                    if preset_name in mapping
                ),
                None,
            )
            binds = blend_group.get("binds")
            has_binding = isinstance(binds, list) and any(
                _has_vrm0_morph_binding(bind, meshes, accessors) for bind in binds
            )
            if standard_group is not None:
                standard_name = reverse_maps[standard_group][preset_name]
                declared[standard_group].add(standard_name)
                if has_binding:
                    supported[standard_group].add(standard_name)
            elif has_binding and preset_name not in known_legacy_names:
                custom_supported += 1

        first_person = legacy.get("firstPerson")
        if isinstance(first_person, dict):
            legacy_look_at = str(first_person.get("lookAtTypeName") or "")
            if legacy_look_at == "Bone":
                look_at_mode = "bone"
            elif legacy_look_at == "BlendShape":
                look_at_mode = "expression"
        if look_at_mode == "none" and supported["gaze"]:
            look_at_mode = "expression"

    groups_report: dict[str, dict[str, Any]] = {}
    for group, names in _VRM1_FACIAL_PRESETS.items():
        available = [name for name in names if name in supported[group]]
        missing = [name for name in names if name not in supported[group]]
        unbound = [name for name in names if name in declared[group] and name not in supported[group]]
        groups_report[group] = {
            "required_presets": list(names),
            "available": available,
            "missing": missing,
            "declared_but_unbound": unbound,
            "complete": not missing,
        }

    morph_target_count = 0
    for mesh in meshes:
        if not isinstance(mesh, dict):
            continue
        primitives = mesh.get("primitives")
        if not isinstance(primitives, list):
            continue
        for primitive in primitives:
            targets = primitive.get("targets") if isinstance(primitive, dict) else None
            if not isinstance(targets, list):
                continue
            morph_target_count += sum(
                _primitive_has_morph_target(primitive, index, accessors)
                for index in range(len(targets))
            )
    lip_sync_complete = groups_report["lip_sync"]["complete"]
    blink_available = bool(groups_report["blink"]["available"])
    basic_face_controls = bool(
        any(supported[group] for group in ("lip_sync", "blink", "emotion"))
    )
    warnings: list[str] = []
    if not groups_report["lip_sync"]["available"]:
        warnings.append("لا توجد أشكال فم مربوطة فعليًا؛ مزامنة الشفاه لن تعمل على هذا الموديل.")
    elif not lip_sync_complete:
        warnings.append(
            "أشكال الفم ناقصة: " + "، ".join(groups_report["lip_sync"]["missing"])
        )
    if not blink_available:
        warnings.append("لا توجد أشكال رمش مربوطة؛ سيعتمد الرمش على العارض أو حركة العظام إن توفرت.")
    if (
        not groups_report["gaze"]["available"]
        and look_at_mode != "bone"
    ):
        warnings.append("لا توجد قنوات نظرات Morph مربوطة ولا LookAt بالعظام؛ حركة العين الموجهة غير متاحة لهذا الموديل.")
    if not groups_report["emotion"]["available"]:
        warnings.append("لا توجد تعبيرات عاطفية قياسية مربوطة؛ قد تعمل التعبيرات المخصصة فقط.")
    warnings.append("وجود Morph Target لا يثبت جودة التشوه؛ يلزم معايرة بصرية على الشخصية نفسها.")

    return {
        "schema": "VRM 1.0" if isinstance(vrmc, dict) or str(vrm_version).startswith("1") else "VRM 0.x",
        "morph_target_count": morph_target_count,
        "groups": groups_report,
        "look_at_mode": look_at_mode,
        "custom_expression_count": custom_supported,
        "has_basic_face_controls": basic_face_controls,
        "lip_sync_complete": lip_sync_complete,
        "blink_available": blink_available,
        "warnings": warnings,
    }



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
        facial_controls = analyze_vrm_facial_controls(document, version_name)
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
            facial_controls=facial_controls,
        )

    def import_model(self, source: str | Path) -> VrmModelInfo:
        """Validate first, then copy into VEIO's ignored local avatar-data folder."""
        info = self.validate(source)
        target = self.model_path
        if Path(info.path).resolve() != target.resolve():
            temporary = target.with_name("luna_avatar.tmp.vrm")
            try:
                shutil.copyfile(info.path, temporary)
                self.validate(temporary)
                os.replace(temporary, target)
            except (OSError, AvatarModelError) as error:
                temporary.unlink(missing_ok=True)
                if isinstance(error, AvatarModelError):
                    raise
                raise AvatarModelError(f"تعذر حفظ نموذج LUNA محليًا: {error}") from None
        saved = self.validate(target)
        metadata = {
            **saved.to_dict(),
            "source_file_name": info.file_name,
            "storage": "local-only",
            "renderer": "three-vrm",
        }
        temporary_metadata = self.metadata_path.with_suffix(".json.tmp")
        temporary_metadata.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary_metadata.replace(self.metadata_path)
        return saved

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
