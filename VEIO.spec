# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

PROJECT_ROOT = Path(SPECPATH).resolve()
MODULE_PATHS = [
    PROJECT_ROOT / "modules" / "core",
    PROJECT_ROOT / "modules" / "core" / "integrations",
    PROJECT_ROOT / "modules" / "study",
    PROJECT_ROOT / "modules" / "learning",
    PROJECT_ROOT / "modules" / "company",
    # main.py inserts modules/ui into sys.path at runtime; without it the
    # static analysis misses modules/ui imports (command_palette) and the
    # packaged app fails at startup with ModuleNotFoundError.
    PROJECT_ROOT / "modules" / "ui",
]
CATALOG_DIR = PROJECT_ROOT / "data" / "catalogs"
ASSETS_DIR = PROJECT_ROOT / "assets"
LICENSES_DIR = PROJECT_ROOT / "THIRD_PARTY_LICENSES"
AVATAR3D_ROOT = PROJECT_ROOT / "modules" / "avatar3d"
AVATAR3D_DIST = AVATAR3D_ROOT / "dist"
FACS_CATALOG = AVATAR3D_ROOT / "vendor" / "motion-engine" / "src" / "facs.json"
LUNA_FACS_EXTRAS = AVATAR3D_ROOT / "src" / "luna-facs-extras.json"
SKILLS_DIR = PROJECT_ROOT / "skills"
skill_datas = [
    (str(path), str(path.parent.relative_to(PROJECT_ROOT)))
    for path in SKILLS_DIR.rglob("*")
    if path.is_file()
]

# Collect the optional MarkItDown conversion runtime only when installed.
# Plugins remain disabled in VEIO's DocumentReader; no remote model client is configured.
markitdown_binaries, markitdown_datas, markitdown_hiddenimports = [], [], []
try:
    import importlib.util
    if importlib.util.find_spec("markitdown") is not None:
        from PyInstaller.utils.hooks import collect_all
        markitdown_datas, markitdown_binaries, markitdown_hiddenimports = collect_all("markitdown")
except Exception:
    pass

catalog_datas = [
    (str(path), "data/catalogs")
    for path in CATALOG_DIR.glob("*")
    if path.is_file()
]
asset_datas = [
    (str(path), str(path.parent.relative_to(PROJECT_ROOT)))
    for path in ASSETS_DIR.rglob("*")
    if path.is_file()
]

license_datas = [
    (str(path), "THIRD_PARTY_LICENSES")
    for path in LICENSES_DIR.glob("*")
    if path.is_file()
]


# Self-contained offline TalkingHead page; preserve the dist directory in the EXE.
avatar3d_datas = [
    (
        str(path),
        str(Path("modules") / "avatar3d" / "dist" / path.relative_to(AVATAR3D_DIST).parent),
    )
    for path in AVATAR3D_DIST.rglob("*")
    if path.is_file()
] if AVATAR3D_DIST.is_dir() else []

# Python behavior uses the original MotionEngine FACS catalog at runtime.
avatar_facs_datas = [
    (str(FACS_CATALOG), "modules/avatar3d/vendor/motion-engine/src")
] if FACS_CATALOG.is_file() else []
avatar_facs_extras_datas = [
    (str(LUNA_FACS_EXTRAS), "modules/avatar3d/src")
] if LUNA_FACS_EXTRAS.is_file() else []

# Collect optional adapters which are imported dynamically by IntegrationHub or
# the selected voice backend. Only packages installed in this build environment
# are collected; model weights and browser binaries remain user-provisioned.
local_adapter_hiddenimports = [
    "loky_qwencleo",
    "loky_browser_agent",
    "loky_windows_uia",
    "modules.voice.service_manager",
    "luna_avatar_companion",
    "luna_avatar_behavior",
    "luna_avatar_director",
]
optional_runtime_binaries, optional_runtime_datas, optional_runtime_hiddenimports = [], [], []
optional_runtime_modules = (
    "playwright",
    # Optional Eryx/WASM guest runtime; collected only when installed in the release build env.
    "eryx",
    "eryx_run",
    "pywinauto",
    "openwakeword",
    "RealtimeSTT",
    "qwencleo_asr",
    "qwen_asr",
    "voicetut_tts",
    "omnivoice",
    "torch",
    "torchaudio",
    "soundfile",
    "duckdb",
)
try:
    import importlib.util
    from PyInstaller.utils.hooks import collect_all
    for _package in optional_runtime_modules:
        try:
            if importlib.util.find_spec(_package) is not None:
                _data, _binaries, _hidden = collect_all(_package)
                optional_runtime_datas.extend(_data)
                optional_runtime_binaries.extend(_binaries)
                optional_runtime_hiddenimports.extend(_hidden)
        except Exception:
            # A broken optional package must not make the lightweight base build fail.
            pass
except Exception:
    pass

# Collect the optional StatsForecast runtime only when the build environment has
# the forecasting extra installed. The base desktop build remains lightweight.
forecast_binaries, forecast_datas, forecast_hiddenimports = [], [], []
try:
    import importlib.util
    if importlib.util.find_spec("statsforecast") is not None:
        from PyInstaller.utils.hooks import collect_all
        forecast_datas, forecast_binaries, forecast_hiddenimports = collect_all("statsforecast")
except Exception:
    pass

# Bundle Google Calendar OAuth dependencies only when the optional integration
# is installed in the release build environment.
google_binaries, google_datas, google_hiddenimports = [], [], []
try:
    import importlib.util
    from PyInstaller.utils.hooks import collect_all
    for _package in (
        "googleapiclient",
        "google.auth",
        "google.oauth2",
        "google_auth_oauthlib",
        "google_auth_httplib2",
        "httplib2",
        "oauthlib",
        "requests_oauthlib",
    ):
        try:
            if importlib.util.find_spec(_package) is not None:
                _data, _binaries, _hidden = collect_all(_package)
                google_datas.extend(_data)
                google_binaries.extend(_binaries)
                google_hiddenimports.extend(_hidden)
        except Exception:
            pass
except Exception:
    pass

datas = [
    (str(PROJECT_ROOT / ".env.example"), "."),
    (str(PROJECT_ROOT / "VERSION"), "."),
    (str(PROJECT_ROOT / "VERSION_INFO_AR.txt"), "."),
    *license_datas,
    (str(PROJECT_ROOT / "packaging" / "windows" / "Start_VEIO.bat"), "."),
    (str(PROJECT_ROOT / "packaging" / "windows" / "README_FIRST_AR.txt"), "."),
    (str(PROJECT_ROOT / "packaging" / "windows" / "check_device_requirements.ps1"), "."),
    (str(PROJECT_ROOT / "packaging" / "windows" / "measure_performance.ps1"), "."),
    *catalog_datas,
    *asset_datas,
    *avatar3d_datas,
    *avatar_facs_datas,
    *avatar_facs_extras_datas,
    *skill_datas,
    *forecast_datas,
    *google_datas,
    *markitdown_datas,
    *optional_runtime_datas,
]

a = Analysis(
    [str(PROJECT_ROOT / "main.py")],
    # Preserve the repository root so PEP 420 namespace imports such as
    # modules.core.core_foundation.* resolve in the frozen application.
    pathex=[str(PROJECT_ROOT), *[str(path) for path in MODULE_PATHS]],
    binaries=[*forecast_binaries, *google_binaries, *markitdown_binaries, *optional_runtime_binaries],
    datas=datas,
    hiddenimports=[
        "personal_systems_center",
        "personal_systems_ui_helpers",
        "app_credentials",
        "integrations.app_credentials",
        "integrations.luna_oauth",
        "modules.foundation.startup_diagnostics",
        # main.py imports a flat compatibility shim which resolves this canonical
        # implementation with importlib at runtime; PyInstaller cannot infer it.
        "modules.core.core_foundation.veio_session_event_store",
        *local_adapter_hiddenimports,
        *forecast_hiddenimports,
        *google_hiddenimports,
        *markitdown_hiddenimports,
        *optional_runtime_hiddenimports,
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VEIO",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(PROJECT_ROOT / "assets" / "branding" / "VEIO_icon.ico"),
    # Keep user data, .env, assets and bundled catalogs beside VEIO.exe.
    contents_directory=".",
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="VEIO",
)
