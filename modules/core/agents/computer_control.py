"""Safe local computer controls and Windows installed-app discovery for LOKY.

Only explicitly named apps, known folders, and allow-listed websites can be
opened. No chat text is ever passed to a shell.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from difflib import get_close_matches
from urllib.parse import urlparse

import luna_gate  # البوابة المركزية — قرار الصلاحية عند نقطة التنفيذ (D-03)
from modules.foundation.permissions import PermissionDenied

APPS: dict[str, str] = {}
APP_DISPLAY_NAMES: dict[str, str] = {}
_SCAN_LOCK = threading.RLock()

WEBSITES = {
    "يوتيوب": "https://www.youtube.com", "youtube": "https://www.youtube.com",
    "جوجل": "https://www.google.com", "google": "https://www.google.com",
    "فيسبوك": "https://www.facebook.com", "facebook": "https://www.facebook.com",
    "واتساب": "https://web.whatsapp.com", "whatsapp": "https://web.whatsapp.com",
    "واتساب ويب": "https://web.whatsapp.com", "gmail": "https://mail.google.com",
    "جيميل": "https://mail.google.com",
}

BUILTIN_APPS = {
    "notepad": "notepad.exe", "المفكرة": "notepad.exe", "نوت باد": "notepad.exe",
    "calculator": "calc.exe", "الحاسبة": "calc.exe", "الآلة الحاسبة": "calc.exe",
    "explorer": "explorer.exe", "مستكشف الملفات": "explorer.exe", "الملفات": "explorer.exe",
    "paint": "mspaint.exe", "الرسام": "mspaint.exe",
    "task manager": "taskmgr.exe", "مدير المهام": "taskmgr.exe",
    "control panel": "control.exe", "لوحة التحكم": "control.exe",
    "settings": "ms-settings:", "الإعدادات": "ms-settings:", "اعدادات": "ms-settings:",
    # عمدًا بدون cmd/powershell: فتح محث أوامر من الشات يعطي صلاحية أوسع من اللازم.
}

FOLDERS = {
    "desktop": "Desktop", "سطح المكتب": "Desktop",
    "downloads": "Downloads", "التنزيلات": "Downloads", "التحميلات": "Downloads",
    "documents": "Documents", "المستندات": "Documents",
    "pictures": "Pictures", "الصور": "Pictures",
    "videos": "Videos", "الفيديوهات": "Videos", "الفيديو": "Videos",
    "music": "Music", "الموسيقى": "Music",
}


def normalize(value: str) -> str:
    value = str(value or "").strip().lower()
    value = re.sub(r"[\u064B-\u065F\u0670]", "", value)
    value = value.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", value)


def _start_menu_roots() -> list[Path]:
    roots: list[Path] = []
    appdata = os.environ.get("APPDATA")
    programdata = os.environ.get("PROGRAMDATA")
    if appdata:
        roots.append(Path(appdata) / "Microsoft/Windows/Start Menu/Programs")
    if programdata:
        roots.append(Path(programdata) / "Microsoft/Windows/Start Menu/Programs")
    return roots


def _register_app(display_name: str, target: str, *, replace: bool = False) -> None:
    label = str(display_name or "").strip()
    key = normalize(label)
    if not key or not target:
        return
    if replace or key not in APPS:
        APPS[key] = str(target)
        APP_DISPLAY_NAMES[key] = label


def _read_start_apps() -> int:
    """Read the Windows Start Apps catalog (Win32 + packaged/UWP entries)."""
    if os.name != "nt":
        return 0
    ps = (
        "$ErrorActionPreference='Stop'; "
        "[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding; "
        "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"
    )
    try:
        completed = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=12, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if completed.returncode != 0 or not completed.stdout.strip():
            return 0
        data = json.loads(completed.stdout.strip())
        if isinstance(data, dict):
            data = [data]
        count = 0
        for item in data if isinstance(data, list) else []:
            if not isinstance(item, dict):
                continue
            name, app_id = item.get("Name"), item.get("AppID")
            if name and app_id:
                _register_app(name, "shell:AppsFolder\\" + str(app_id))
                count += 1
        return count
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError):
        return 0


def _read_app_paths() -> int:
    """Discover executable registrations from Windows App Paths registry keys."""
    if os.name != "nt":
        return 0
    try:
        import winreg
    except ImportError:
        return 0

    locations = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\App Paths"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\App Paths"),
    ]
    views = [getattr(winreg, "KEY_WOW64_64KEY", 0), getattr(winreg, "KEY_WOW64_32KEY", 0)]
    count = 0
    for hive, subkey in locations:
        for view in views:
            try:
                root = winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ | view)
            except OSError:
                continue
            with root:
                index = 0
                while True:
                    try:
                        child_name = winreg.EnumKey(root, index)
                    except OSError:
                        break
                    index += 1
                    try:
                        child = winreg.OpenKey(root, child_name)
                        with child:
                            raw, _ = winreg.QueryValueEx(child, None)
                        exe = Path(str(raw).strip().strip('"'))
                        if exe.is_file() and exe.suffix.lower() == ".exe":
                            _register_app(exe.stem, str(exe))
                            count += 1
                    except OSError:
                        continue
    return count


def _read_uninstall_entries() -> int:
    """Use a registered DisplayIcon only when it resolves to a real executable.

    UninstallString is deliberately never used as a launch target.
    """
    if os.name != "nt":
        return 0
    try:
        import winreg
    except ImportError:
        return 0
    paths = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    views = [getattr(winreg, "KEY_WOW64_64KEY", 0), getattr(winreg, "KEY_WOW64_32KEY", 0)]
    count = 0
    for hive, path in paths:
        for view in views:
            try:
                root = winreg.OpenKey(hive, path, 0, winreg.KEY_READ | view)
            except OSError:
                continue
            with root:
                index = 0
                while True:
                    try:
                        sub_name = winreg.EnumKey(root, index)
                    except OSError:
                        break
                    index += 1
                    try:
                        key = winreg.OpenKey(root, sub_name)
                        with key:
                            display, _ = winreg.QueryValueEx(key, "DisplayName")
                            try:
                                icon, _ = winreg.QueryValueEx(key, "DisplayIcon")
                            except OSError:
                                icon = ""
                        if not display or not icon:
                            continue
                        # DisplayIcon can be: "C:\\Path\\app.exe",0 or an unquoted path.
                        match = re.match(r'^\s*"([^\"]+\.exe)"|^\s*([^,]+?\.exe)(?:,|$)', str(icon), re.I)
                        candidate = (match.group(1) or match.group(2)).strip() if match else ""
                        exe = Path(candidate)
                        if candidate and exe.is_file():
                            _register_app(str(display), str(exe))
                            count += 1
                    except (OSError, TypeError, ValueError):
                        continue
    return count


def scan_apps() -> dict[str, str]:
    """Index Start Apps, Start Menu shortcuts, App Paths, and safe registry icons."""
    with _SCAN_LOCK:
        return _scan_apps_locked()


def _scan_apps_locked() -> dict[str, str]:
    APPS.clear()
    APP_DISPLAY_NAMES.clear()
    _read_start_apps()
    _read_app_paths()
    _read_uninstall_entries()

    for root in _start_menu_roots():
        try:
            if not root.exists() or not root.is_dir():
                continue
            for path in root.rglob("*"):
                if not path.is_file() or path.suffix.lower() not in {".lnk", ".exe"}:
                    continue
                try:
                    if len(path.relative_to(root).parts) > 6:
                        continue
                except ValueError:
                    continue
                _register_app(path.stem, str(path))
        except (OSError, PermissionError):
            continue

    for label, target in BUILTIN_APPS.items():
        _register_app(label, target)
    return dict(APPS)


def refresh_apps() -> dict[str, str]:
    return scan_apps()


def list_installed_apps(limit: int = 100) -> list[str]:
    """Return sorted display names from the latest Windows app catalog scan."""
    if not APPS:
        scan_apps()
    names = sorted(set(APP_DISPLAY_NAMES.values()), key=str.casefold)
    return names[:max(1, min(int(limit), 250))]


FUZZY_CUTOFF = 0.85


def find_app_candidates(name: str, limit: int = 5) -> list[str]:
    """Return display names that plausibly match ``name`` (best first).

    Matching tiers: exact -> whole-word containment -> strict fuzzy. A short
    query such as "word" must never silently resolve to "wordpad".
    """
    key = normalize(name)
    if not key:
        return []
    with _SCAN_LOCK:
        if not APPS:
            scan_apps()
        keys = list(APPS)
    if key in APPS:
        return [key]
    words = key.split()
    contained = [k for k in keys if set(words) <= set(k.split())]
    if contained:
        return sorted(contained, key=len)[:limit]
    return get_close_matches(key, keys, n=limit, cutoff=FUZZY_CUTOFF)


def find_app(name: str) -> str | None:
    """Resolve a spoken/typed name to ONE launch target, or None if unsure.

    Ambiguity returns None on purpose: launching the wrong program is worse
    than asking the user to be more specific.
    """
    candidates = find_app_candidates(name)
    if not candidates:
        return None
    if len(candidates) == 1:
        return APPS[candidates[0]]
    key = normalize(name)
    if candidates[0] == key:
        return APPS[key]
    # several whole-word matches: pick only if all point to the same target
    targets = {APPS[c] for c in candidates}
    return targets.pop() if len(targets) == 1 else None


def _central_user_gate(permission: str, description: str) -> str | None:
    """D-03: تحقق مركزي عند نقطة التنفيذ لأفعال أصل-المستخدم.

    يُرجع None عند السماح، أو رسالة رفض عربية عند الرفض. الأصل 'user' لأن هذه
    الدوال تُستدعى من أوامر الدردشة المباشرة؛ مسار الوكيل يمرر بوابة origin='agent'
    الخاصة به في loky_computer_agent قبل الوصول إلى هنا (دفاع مزدوج موثّق).
    """
    try:
        luna_gate.require(permission, description, origin='user')
    except PermissionDenied as exc:
        return f'رُفض بواسطة نظام الصلاحيات المركزية: {exc}'
    return None


def launch_app(name: str) -> tuple[bool, str]:
    target = find_app(name)
    if not target:
        options = [APP_DISPLAY_NAMES.get(c, c) for c in find_app_candidates(name)]
        if len(options) > 1:
            return False, f"في أكتر من تطبيق قريب من «{name}»: " + "، ".join(options) + ". حدد الاسم بدقة."
        return False, f"مش لاقي تطبيق باسم: {name}. جرّب: اعرض التطبيقات المثبتة."
    denied = _central_user_gate('app_control', f'launch app: {name}')
    if denied:
        return False, denied
    try:
        if os.name == "nt":
            os.startfile(target)
        elif target.startswith(("http://", "https://")):
            webbrowser.open(target, new=2)
        else:
            subprocess.Popen([target], shell=False, close_fds=True)
        return True, f"تم إرسال طلب فتح {name}."
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"تعذر فتح {name}: {exc}"


def open_folder(name: str) -> tuple[bool, str]:
    key = normalize(name)
    folder_name = next((value for label, value in FOLDERS.items() if normalize(label) == key), None)
    if not folder_name:
        return False, f"اسم المجلد غير معروف: {name}"
    path = Path.home() / folder_name
    if not path.exists():
        return False, f"المجلد غير موجود: {path}"
    denied = _central_user_gate('app_control', f'open folder: {name}')
    if denied:
        return False, denied
    try:
        if os.name == "nt":
            os.startfile(str(path))
        else:
            subprocess.Popen(["xdg-open", str(path)], shell=False)
        return True, f"تم فتح مجلد {name}."
    except OSError as exc:
        return False, f"تعذر فتح المجلد: {exc}"


def _open_website(name: str) -> tuple[bool, str] | None:
    key = normalize(name)
    url = next((value for label, value in WEBSITES.items() if normalize(label) == key), None)
    if not url:
        return None
    try:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            return False, "عنوان الموقع غير آمن."
        denied = _central_user_gate('browser', f'open website: {url}')
        if denied:
            return False, denied
        opened = webbrowser.open(url, new=2)
        return (True, f"تم فتح {name}.") if opened else (False, "تعذر فتح المتصفح.")
    except Exception as exc:
        return False, f"تعذر فتح الموقع: {exc}"


def execute_command(command: str) -> str | None:
    """Interpret explicit Arabic/English app, website, folder, and list commands."""
    text = str(command or "").strip()
    if not text:
        return None
    normalized = normalize(text)

    refresh_phrases = {"حدّث قائمة التطبيقات", "حدث قائمة التطبيقات", "حدّث البرامج", "refresh app list"}
    if normalized in {normalize(x) for x in refresh_phrases}:
        found = refresh_apps()
        return f"حدّثت فهرس التطبيقات. عدد الأسماء المتاحة: {len(found)}."

    list_phrases = {
        "اعرض التطبيقات المثبته", "اعرض التطبيقات", "قائمة التطبيقات",
        "اعرض البرامج المثبته", "اعرض البرامج", "قائمة البرامج",
        "list installed apps", "show installed apps", "list apps",
    }
    if normalized in {normalize(x) for x in list_phrases}:
        names = list_installed_apps(100)
        if not names:
            return "لم أتمكن من العثور على تطبيقات في قائمة Windows."
        return "التطبيقات التي وجدتها على الجهاز:\n" + "\n".join(f"• {name}" for name in names)

    prefixes = ("افتح ", "فتح ", "شغل ", "شغّل ", "open ", "launch ", "run ")
    action = next((p for p in prefixes if normalized.startswith(normalize(p))), None)
    if action is None:
        if normalized.startswith(("نفذ ", "execute ", "شغل امر ", "نفذ امر ", "اكتب امر ")):
            return "تنفيذ أوامر النظام الحرة غير مفعّل حفاظًا على أمان الكمبيوتر. أقدر أفتح البرامج والمواقع والمجلدات المعروفة فقط."
        return None

    target = text[len(action):].strip().strip('"\'')
    target = re.sub(r"^(?:من فضلك|لو سمحت)\s+", "", target, flags=re.IGNORECASE).strip()
    if not target:
        return "حدد اسم البرنامج أو الموقع أو المجلد."

    website_result = _open_website(target)
    if website_result is not None:
        return website_result[1]

    folder_key = normalize(target)
    if any(normalize(k) == folder_key for k in FOLDERS):
        return open_folder(target)[1]

    success, message = launch_app(target)
    return message


def _background_initial_scan() -> None:
    try:
        scan_apps()
    except Exception:
        pass


# Scanning can take several seconds (PowerShell + registry); never block startup.
threading.Thread(target=_background_initial_scan, name="loky-app-scan", daemon=True).start()
