"""التحكم في الكمبيوتر من الموبايل (بعد الربط): قائمة أوامر مسموحة بس، ومفيش تنفيذ أوامر حرة.

* الأوامر العادية (قفل الشاشة، الصوت، الميديا، فتح تطبيق/موقع، لقطة شاشة) بتتنفّذ على طول.
* الأوامر الخطيرة (إطفاء، ريستارت، سكون) بتحتاج تأكيد على مرحلتين: الطلب الأول بيرجّع توكن قصير (30 ثانية)
  ومرة واحدة، والتنفيذ بيحصل بس لما الموبايل يبعته تاني. الإطفاء/الريستارت فيهم مهلة 30 ثانية وتقدر تلغيهم.
* التحكم نفسه مقفول افتراضيًا على الكمبيوتر ولازم المستخدم يفعّله (loky_link بيتحقق قبل ما ينادي هنا).
* نظام التشغيل بيتعمل عن طريق كائن api يتبدّل في الاختبارات، فالمنطق بيتختبر من غير ويندوز.
"""
from __future__ import annotations

import base64
import io
import json
import mimetypes
import os
import re
import secrets
import subprocess
import time
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

import luna_gate  # البوابة المركزية للصلاحيات — تتكامل مع حارسات هذا الموديول
from modules.foundation.permissions import PermissionDenied

SAFE_ACTIONS = {"lock", "volume_up", "volume_down", "mute", "play_pause", "next", "prev",
                "open_app", "open_url", "screenshot", "cancel_power"}
DANGEROUS_ACTIONS = {"sleep", "shutdown", "restart"}
# --- الإصدار 10: مراقبة، ملفات، ماوس/كيبورد، حافظة، ماكرو ---
MONITOR_ACTIONS = {"status", "processes"}
FILE_ACTIONS = {"list_dir", "search_files", "put_file"}
INPUT_ACTIONS = {"mouse_move", "mouse_abs", "mouse_click", "scroll", "type_text", "key_combo"}
CLIP_ACTIONS = {"clip_get", "clip_set"}
MACRO_ACTIONS = {"macro_list", "macro_run", "macro_save", "macro_delete"}
# أوامر بتتأكد على مرحلتين (التوكن مربوط بالأمر وبالمعطى): إغلاق برنامج وتنزيل ملف من الكمبيوتر.
CONFIRM_ACTIONS = {"kill_process", "get_file"}
SAFE_ACTIONS = SAFE_ACTIONS | MONITOR_ACTIONS | FILE_ACTIONS | INPUT_ACTIONS | CLIP_ACTIONS | MACRO_ACTIONS
ALL_ACTIONS = SAFE_ACTIONS | DANGEROUS_ACTIONS | CONFIRM_ACTIONS
MAX_FILE = 8 * 1024 * 1024
MAX_FILE_BASE64_CHARS = 4 * ((MAX_FILE + 2) // 3)
MAX_TYPE = 300
MAX_LIST = 200
MAX_MACROS = 30
MAX_STEPS = 12
MACRO_STEP_ACTIONS = {"open_app", "open_url", "volume_up", "volume_down", "mute", "play_pause", "next", "prev", "lock", "key_combo", "wait"}
PROTECTED_PROCS = {"system", "system idle process", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe",
                   "smss.exe", "svchost.exe", "dwm.exe", "explorer.exe", "registry", "memory compression", "fontdrvhost.exe"}
# أسماء مسارات ما بتتعرضش ولا بتتنزّل أبدًا (مفاتيح، كلمات سر، إعدادات لوكي السرية).
BLOCKED_PARTS = {".ssh", ".gnupg", ".aws", ".azure", ".kube", "lok_data", "credentials", "appdata", "$recycle.bin", "system volume information"}
BLOCKED_NAMES = {".env", ".git-credentials", "id_rsa", "id_ed25519", "login data", "cookies", "web data", "ntuser.dat"}
BLOCKED_EXT = {".pem", ".key", ".pfx", ".p12", ".kdbx", ".jks", ".keystore"}
KEY_COMBOS = {
    "enter": [0x0D], "esc": [0x1B], "tab": [0x09], "backspace": [0x08], "delete": [0x2E], "space": [0x20],
    "up": [0x26], "down": [0x28], "left": [0x25], "right": [0x27], "home": [0x24], "end": [0x23],
    "pgup": [0x21], "pgdn": [0x22], "f5": [0x74], "f11": [0x7A],
    "alt+tab": [0x12, 0x09], "win+d": [0x5B, 0x44], "alt+f4": [0x12, 0x73],
    "ctrl+c": [0x11, 0x43], "ctrl+v": [0x11, 0x56], "ctrl+x": [0x11, 0x58], "ctrl+a": [0x11, 0x41], "ctrl+z": [0x11, 0x5A],
    "ctrl+w": [0x11, 0x57], "ctrl+t": [0x11, 0x54], "ctrl+l": [0x11, 0x4C], "ctrl+tab": [0x11, 0x09],
}
CONFIRM_TTL = 30
POWER_DELAY = 30
MAX_ARG = 200
SHOT_MAX_WIDTH = 1280

_VK = {"volume_up": 0xAF, "volume_down": 0xAE, "mute": 0xAD, "next": 0xB0, "prev": 0xB1, "play_pause": 0xB3}
DANGEROUS_LABELS = {"sleep": "سكون الكمبيوتر", "shutdown": "إطفاء الكمبيوتر", "restart": "إعادة تشغيل الكمبيوتر"}


def mac_addresses() -> list[str]:
    """عناوين MAC بتاعة كروت الشبكة (للتشغيل عن بعد Wake-on-LAN). بتتعرض للموبايل المربوط بس."""
    macs: list[str] = []
    if os.name == "nt":
        try:
            out = subprocess.run(["getmac", "/fo", "csv", "/nh"], capture_output=True, text=True, timeout=5).stdout
            for raw in re.findall(r"([0-9A-Fa-f]{2}(?:-[0-9A-Fa-f]{2}){5})", out):
                macs.append(raw.replace("-", ":").lower())
        except (OSError, subprocess.SubprocessError):
            pass
    if not macs:
        import uuid
        node = uuid.getnode()
        if not (node >> 40) & 1:  # بت multicast = عنوان عشوائي مش حقيقي
            macs.append(":".join(f"{(node >> s) & 0xFF:02x}" for s in range(40, -1, -8)))
    return list(dict.fromkeys(macs))


class WindowsApi:
    """التنفيذ الحقيقي (ويندوز). أي حاجة مش مدعومة بترمي RuntimeError برسالة عربي."""

    def _need_windows(self):
        if os.name != "nt":
            raise RuntimeError("التحكم ده شغّال على ويندوز بس.")

    def lock(self):
        self._need_windows()
        import ctypes
        if not ctypes.windll.user32.LockWorkStation():
            raise RuntimeError("ما قدرتش أقفل الشاشة.")

    def key(self, name: str, times: int = 1):
        self._need_windows()
        import ctypes
        vk = _VK[name]
        for _ in range(max(1, min(int(times), 25))):
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
            time.sleep(0.02)

    def launch_app(self, name: str):
        import computer_control
        return computer_control.launch_app(name)

    def open_url(self, url: str):
        if not webbrowser.open(url, new=2):
            raise RuntimeError("ما قدرتش أفتح المتصفح.")

    def screenshot(self) -> bytes:
        try:
            from PIL import ImageGrab
        except ImportError as exc:
            raise RuntimeError("لقطة الشاشة محتاجة Pillow (pip install pillow).") from exc
        img = ImageGrab.grab().convert("RGB")
        if img.width > SHOT_MAX_WIDTH:
            img = img.resize((SHOT_MAX_WIDTH, int(img.height * SHOT_MAX_WIDTH / img.width)))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=70)
        return buf.getvalue()

    # ----- مراقبة -----
    def sys_status(self) -> dict:
        try:
            import psutil
        except ImportError as exc:
            raise RuntimeError("حالة الجهاز محتاجة psutil (pip install psutil).") from exc
        vm = psutil.virtual_memory()
        home = os.path.expanduser("~")
        du = psutil.disk_usage(os.path.splitdrive(home)[0] + os.sep if os.name == "nt" else "/")
        bat = None
        try:
            b = psutil.sensors_battery()
            if b is not None:
                bat = {"percent": round(b.percent), "plugged": bool(b.power_plugged)}
        except (AttributeError, OSError):
            bat = None
        return {"cpu": psutil.cpu_percent(interval=0.3), "ram_percent": vm.percent, "ram_total": vm.total, "ram_used": vm.used,
                "disk_percent": du.percent, "disk_free": du.free, "disk_total": du.total, "battery": bat,
                "uptime_s": int(time.time() - psutil.boot_time())}

    def processes(self, limit: int = 15) -> list:
        import psutil
        rows = []
        for p in psutil.process_iter(["pid", "name", "memory_info"]):
            try:
                rows.append({"pid": p.info["pid"], "name": p.info["name"] or "?", "mem_mb": round((p.info["memory_info"].rss if p.info["memory_info"] else 0) / 1048576)})
            except (psutil.Error, OSError):
                continue
        rows.sort(key=lambda r: r["mem_mb"], reverse=True)
        return rows[:limit]

    def kill(self, name: str) -> int:
        import psutil
        n = 0
        me = os.getpid()
        for p in psutil.process_iter(["pid", "name"]):
            try:
                if (p.info["name"] or "").lower() == name.lower() and p.info["pid"] != me:
                    p.terminate()
                    n += 1
            except (psutil.Error, OSError):
                continue
        return n

    # ----- ملفات (المسارات بتتفحص في PcRemote قبل ما توصل هنا) -----
    def list_dir(self, path: str) -> list:
        rows = []
        with os.scandir(path) as it:
            for e in it:
                try:
                    st = e.stat()
                    rows.append({"name": e.name, "dir": e.is_dir(), "size": 0 if e.is_dir() else st.st_size, "mtime": int(st.st_mtime)})
                except OSError:
                    continue
        return rows

    def read_file(self, path: str) -> bytes:
        with open(path, "rb") as f:
            return f.read(MAX_FILE + 1)

    def write_file(self, path: str, raw: bytes):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "xb") as f:
            f.write(raw)

    # ----- ماوس وكيبورد -----
    def mouse_move(self, dx: int, dy: int):
        self._need_windows()
        import ctypes
        from ctypes import wintypes
        pt = wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        ctypes.windll.user32.SetCursorPos(pt.x + int(dx), pt.y + int(dy))

    def mouse_abs(self, fx: int, fy: int):
        """نقل المؤشر لنقطة على الشاشة؛ fx/fy بالألف (0-1000) من العرض/الارتفاع."""
        self._need_windows()
        import ctypes
        w = ctypes.windll.user32.GetSystemMetrics(0)
        h = ctypes.windll.user32.GetSystemMetrics(1)
        ctypes.windll.user32.SetCursorPos(int(w * fx / 1000), int(h * fy / 1000))

    def mouse_click(self, kind: str):
        self._need_windows()
        import ctypes
        down, up = (0x0008, 0x0010) if kind == "right" else (0x0002, 0x0004)
        for _ in range(2 if kind == "double" else 1):
            ctypes.windll.user32.mouse_event(down, 0, 0, 0, 0)
            ctypes.windll.user32.mouse_event(up, 0, 0, 0, 0)
            time.sleep(0.04)

    def scroll(self, amount: int):
        self._need_windows()
        import ctypes
        ctypes.windll.user32.mouse_event(0x0800, 0, 0, int(amount) * 120, 0)

    def hotkey(self, vks: list):
        self._need_windows()
        import ctypes
        for vk in vks:
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        for vk in reversed(vks):
            ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
        time.sleep(0.02)

    def type_text(self, text: str):
        """كتابة يونيكود (عربي كمان) عن طريق SendInput."""
        self._need_windows()
        import ctypes
        from ctypes import wintypes

        class KI(ctypes.Structure):
            _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

        class MI(ctypes.Structure):
            _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

        class U(ctypes.Union):
            _fields_ = [("ki", KI), ("mi", MI)]

        class INPUT(ctypes.Structure):
            _fields_ = [("type", wintypes.DWORD), ("u", U)]

        for ch in text:
            if ch == "\n":
                self.hotkey([0x0D])
                continue
            for flag in (0x0004, 0x0004 | 0x0002):
                inp = INPUT(1, U(ki=KI(0, ord(ch) if ord(ch) < 0x10000 else 0x3F, flag, 0, 0)))
                ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
            time.sleep(0.005)

    # ----- حافظة -----
    def clip_get(self) -> str:
        self._need_windows()
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw"],
                             capture_output=True, text=True, encoding="utf-8", timeout=8).stdout
        return out.rstrip("\r\n")

    def clip_set(self, text: str):
        self._need_windows()
        subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::InputEncoding=[Text.Encoding]::UTF8; Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
                       input=text, text=True, encoding="utf-8", timeout=8, check=True)

    def power(self, kind: str):
        self._need_windows()
        if kind == "sleep":
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], shell=False)
        elif kind in ("shutdown", "restart"):
            flag = "/s" if kind == "shutdown" else "/r"
            subprocess.Popen(["shutdown", flag, "/t", str(POWER_DELAY)], shell=False)
        else:
            raise RuntimeError("أمر طاقة غير معروف.")

    def cancel_power(self):
        self._need_windows()
        subprocess.Popen(["shutdown", "/a"], shell=False)


class PcRemote:
    def __init__(self, api=None, clock=time.monotonic, roots=None, macros_path=None, inbox=None, sleep=time.sleep):
        self.api = api or WindowsApi()
        self.clock = clock
        self.sleep = sleep
        self._tokens: dict[str, tuple[str, float]] = {}
        home = Path(os.path.expanduser("~"))
        self.roots = [Path(r).resolve() for r in (roots or [home])]
        self.inbox = Path(inbox) if inbox else home / "Downloads" / "LUNA"
        self.macros_path = Path(macros_path) if macros_path else Path("lok_data") / "pc_macros.json"

    # ---- تأكيد الأوامر الخطيرة ----
    @staticmethod
    def _tkey(action: str, arg: str) -> str:
        # الإطفاء وأخواته: التوكن مربوط بالأمر بس. إغلاق برنامج/تنزيل ملف: مربوط بالأمر والمعطى.
        return f"{action}|{arg}" if action in CONFIRM_ACTIONS else action

    def _issue(self, action: str, arg: str = "") -> str:
        now = self.clock()
        self._tokens = {t: v for t, v in self._tokens.items() if v[1] > now}
        token = secrets.token_urlsafe(8)
        self._tokens[token] = (self._tkey(action, arg), now + CONFIRM_TTL)
        return token

    def _consume(self, action: str, token: str, arg: str = "") -> bool:
        entry = self._tokens.pop(str(token or ""), None)
        return bool(entry and entry[0] == self._tkey(action, arg) and entry[1] > self.clock())

    @staticmethod
    def _central(permission: str, description: str) -> None:
        """Central authorization gate for PcRemote - called immediately BEFORE execution.

        Truthful origin for every PcRemote action is remote_user (commands from the
        paired phone via loky_link.pc_action). Policy is fail-closed:

        - No configured gate: DENY for every protected action - local confirmation
          tokens are an extra layer only and never substitute central authorization.
        - With a configured gate: central check is mandatory - a local token cannot
          bypass it (invalid/expired/consumed/revoked approval or emergency stop =
          denied even with a valid local token).
        """
        luna_gate.require_configured(permission, description, origin="remote_user")

    # ---- المسارات ----
    def _safe_path(self, raw: str, *, must_exist=True) -> Path:
        raw = (raw or "").strip().strip('"')
        p = Path(os.path.expanduser(raw)) if raw else self.roots[0]
        if not p.is_absolute():
            p = self.roots[0] / p
        try:
            rp = p.resolve()
        except OSError as exc:
            raise ValueError("المسار مش صالح.") from exc
        allowed_root = next((root for root in self.roots if rp == root or root in rp.parents), None)
        if allowed_root is None:
            raise ValueError("المسار ده برّه الأماكن المسموح بيها (مجلد المستخدم).")
        # Evaluate blocked folders only below the caller-approved root. Ancestors
        # such as Windows AppData\\Local\\Temp are environment paths, not requested files.
        relative_parts = rp.relative_to(allowed_root).parts
        low = [part.lower() for part in relative_parts]
        if any(part in BLOCKED_PARTS for part in low) or rp.name.lower() in BLOCKED_NAMES or rp.suffix.lower() in BLOCKED_EXT or rp.name.lower().startswith("link_"):
            raise ValueError("المسار ده محمي ومش متاح من الموبايل.")
        if must_exist and not rp.exists():
            raise ValueError("المسار مش موجود.")
        return rp

    @staticmethod
    def _visible(name: str) -> bool:
        n = name.lower()
        return not (n in BLOCKED_NAMES or n in BLOCKED_PARTS or Path(n).suffix in BLOCKED_EXT or n.startswith("link_"))

    @staticmethod
    def _clean_url(arg: str) -> str:
        url = arg.strip()
        if not re.match(r"^https?://", url, re.I):
            url = "https://" + url
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or " " in parsed.netloc:
            raise ValueError("الرابط مش صالح.")
        return url

    # ---- الأوامر الجديدة ----
    def _macros(self) -> dict:
        try:
            data = json.loads(self.macros_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_macros(self, data: dict):
        self.macros_path.parent.mkdir(parents=True, exist_ok=True)
        self.macros_path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    @staticmethod
    def _combo(arg: str) -> str:
        c = re.sub(r"\s+", "", arg.lower())
        if c not in KEY_COMBOS:
            raise ValueError("الاختصار ده مش مسموح. المتاح: " + "، ".join(sorted(KEY_COMBOS)))
        return c

    def _clean_steps(self, steps) -> list:
        if not isinstance(steps, list) or not steps or len(steps) > MAX_STEPS:
            raise ValueError(f"الماكرو لازم يبقى من 1 لـ {MAX_STEPS} خطوات.")
        out = []
        for st in steps:
            a = str((st or {}).get("action", "")).strip()
            g = str((st or {}).get("arg", "")).strip()[:MAX_ARG]
            if a not in MACRO_STEP_ACTIONS:
                raise ValueError(f"الخطوة «{a}» مش مسموحة في الماكرو.")
            if a == "key_combo":
                g = self._combo(g)
            if a == "open_url":
                g = self._clean_url(g)
            if a == "open_app" and not g:
                raise ValueError("اسم التطبيق فين؟")
            if a == "wait":
                g = str(max(1, min(int(g or 1), 10)))
            out.append({"action": a, "arg": g})
        return out

    def _run_new(self, action: str, arg: str, confirm_token: str, data) -> dict | None:
        api = self.api
        data = data if isinstance(data, dict) else {}
        if action == "status":
            st = api.sys_status()
            gb = lambda n: round(n / 1073741824, 1)  # noqa: E731
            lines = [f"المعالج: {st['cpu']:.0f}%", f"الرام: {st['ram_percent']:.0f}% ({gb(st['ram_used'])} من {gb(st['ram_total'])} جيجا)",
                     f"القرص: فاضل {gb(st['disk_free'])} جيجا من {gb(st['disk_total'])}"]
            if st.get("battery"):
                lines.append(f"البطارية: {st['battery']['percent']}%" + (" (بتشحن)" if st["battery"]["plugged"] else ""))
            up = st.get("uptime_s", 0)
            lines.append(f"شغّال من: {up // 3600} ساعة و{(up % 3600) // 60} دقيقة")
            return {"ok": True, "message": "حالة الكمبيوتر:\n" + "\n".join(lines), "data": st}
        if action == "processes":
            rows = api.processes(15)
            return {"ok": True, "message": "أكتر البرامج استهلاكًا للرام:\n" + "\n".join(f"{r['name']} — {r['mem_mb']} ميجا" for r in rows), "data": rows}
        if action == "kill_process":
            name = arg.strip()
            if not name or name.lower() in PROTECTED_PROCS or "/" in name or "\\" in name:
                return {"ok": False, "message": "البرنامج ده محمي أو الاسم مش صالح."}
            if not self._consume(action, confirm_token, arg):
                return {"ok": False, "needs_confirm": True, "token": self._issue(action, arg), "ttl": CONFIRM_TTL, "message": f"تأكيد: أقفل كل نوافذ «{name}» بالقوة؟ أي شغل مش محفوظ فيه هيضيع."}
            # البوابة المركزية مباشرة قبل التنفيذ الفعلي — رمز التأكيد المحلي لا يتجاوزها.
            self._central('app_control', f'kill_process: {name}')
            n = api.kill(name)
            return {"ok": n > 0, "message": f"قفلت {n} عملية من «{name}»." if n else f"ما لقيتش برنامج شغّال اسمه «{name}»."}
        if action == "list_dir":
            p = self._safe_path(arg)
            if not p.is_dir():
                raise ValueError("ده مش مجلد.")
            self._central('privacy_read', f'list_dir: {p}')
            rows = [r for r in api.list_dir(str(p)) if self._visible(r["name"])]
            rows.sort(key=lambda r: (not r["dir"], r["name"].lower()))
            more = len(rows) > MAX_LIST
            return {"ok": True, "message": f"{p} ({len(rows)} عنصر)" + (" — اتعرض أول %d" % MAX_LIST if more else ""), "data": {"path": str(p), "parent": str(p.parent) if p != self.roots[0] and p.parent != p else "", "items": rows[:MAX_LIST]}}
        if action == "search_files":
            q = arg.strip().lower()
            if len(q) < 2:
                raise ValueError("اكتب حرفين على الأقل للبحث.")
            self._central('privacy_read', f'search_files: {arg[:60]}')
            base = self._safe_path(str(data.get("root", "")) if data.get("root") else "")
            found, scanned = [], 0
            for dirpath, dirs, files in os.walk(base):
                dirs[:] = [d for d in dirs if self._visible(d)]
                for f in files + dirs:
                    scanned += 1
                    if q in f.lower() and self._visible(f):
                        full = os.path.join(dirpath, f)
                        found.append({"path": full, "name": f, "dir": os.path.isdir(full)})
                        if len(found) >= 40:
                            break
                if len(found) >= 40 or scanned > 60000:
                    break
            return {"ok": True, "message": f"لقيت {len(found)} نتيجة لـ«{arg}»." if found else f"ما لقيتش حاجة اسمها «{arg}».", "data": {"items": found}}
        if action == "get_file":
            p = self._safe_path(arg)
            if not p.is_file():
                raise ValueError("ده مش ملف.")
            size = p.stat().st_size
            if size > MAX_FILE:
                return {"ok": False, "message": f"الملف كبير ({size // 1048576} ميجا). الحد {MAX_FILE // 1048576} ميجا."}
            if not self._consume(action, confirm_token, arg):
                return {"ok": False, "needs_confirm": True, "token": self._issue(action, arg), "ttl": CONFIRM_TTL, "message": f"تأكيد: أنزّل الملف «{p.name}» ({max(1, size // 1024)} كيلو) على الموبايل؟"}
            self._central('privacy_read', f'get_file: {p.name}')
            raw = api.read_file(str(p))
            # Re-check the bytes returned by the adapter, not only the earlier
            # stat() result: the file may grow between the size check and read,
            # and injected/custom adapters must obey the same transfer limit.
            if not isinstance(raw, (bytes, bytearray)):
                return {"ok": False, "message": "تعذر قراءة الملف بصيغة آمنة."}
            if len(raw) > MAX_FILE:
                return {"ok": False, "message": f"حجم الملف تغيّر وأصبح أكبر من حد التنزيل ({MAX_FILE // 1048576} ميجا)."}
            return {"ok": True, "message": f"نزّلت «{p.name}».", "file": base64.b64encode(raw).decode("ascii"), "filename": p.name,
                    "mime": mimetypes.guess_type(p.name)[0] or "application/octet-stream"}
        if action == "put_file":
            name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", os.path.basename(str(data.get("filename", "")))).strip(". ")[:120]
            if not name or Path(name).suffix.lower() in BLOCKED_EXT | {".exe", ".bat", ".cmd", ".ps1", ".vbs", ".msi", ".scr", ".lnk", ".js", ".jar", ".dll", ".reg"}:
                raise ValueError("اسم الملف مش صالح أو نوعه مش مسموح (تنفيذي).")
            encoded_content = data.get("content")
            if not isinstance(encoded_content, str) or not encoded_content:
                raise ValueError("محتوى الملف مش صالح.")
            # Reject oversized encoded bodies before allocating the decoded buffer.
            if len(encoded_content) > MAX_FILE_BASE64_CHARS:
                raise ValueError("الملف أكبر من الحد المسموح قبل فك الترميز.")
            try:
                raw = base64.b64decode(encoded_content, validate=True)
            except ValueError as exc:
                raise ValueError("محتوى الملف مش صالح.") from exc
            if not raw or len(raw) > MAX_FILE:
                raise ValueError("الملف فاضي أو أكبر من الحد المسموح.")
            # The upload inbox is a write destination, so it must obey the same
            # caller-approved roots as paths that are read from the device.
            inbox = self._safe_path(str(self.inbox), must_exist=False)
            inbox.mkdir(parents=True, exist_ok=True)
            inbox = self._safe_path(str(inbox), must_exist=True)
            if not inbox.is_dir():
                raise ValueError("مجلد استقبال الملفات ليس مجلدًا صالحًا.")
            target = inbox / name
            i = 1
            while target.exists():
                # Keep using the canonical, already-validated directory. Do not
                # re-resolve the caller-configured path for collision suffixes.
                target = inbox / f"{Path(name).stem}_{i}{Path(name).suffix}"
                i += 1
            # كتابة ملف من الجهاز البعيد = أصل-وكيل — بوابة fs_write مباشرة قبل التنفيذ الفعلي.
            self._central('fs_write', f'put_file: {target.name}')
            api.write_file(str(target), raw)
            return {"ok": True, "message": f"حفظت «{target.name}» في {inbox}."}
        if action == "mouse_move":
            try:
                dx, dy = (int(x) for x in re.split(r"[,\s]+", arg.strip())[:2])
            except ValueError as exc:
                raise ValueError("الحركة لازم تبقى «dx,dy».") from exc
            self._central('app_control', 'mouse_move')
            api.mouse_move(max(-2000, min(dx, 2000)), max(-2000, min(dy, 2000)))
            return {"ok": True, "message": ""}
        if action == "mouse_abs":
            try:
                parts = re.split(r"[,\s]+", arg.strip())
                fx, fy = int(parts[0]), int(parts[1])
            except (ValueError, IndexError) as exc:
                raise ValueError("المكان لازم يبقى «x,y» (من 0 لـ 1000).") from exc
            self._central('app_control', 'mouse_abs')
            api.mouse_abs(max(0, min(fx, 1000)), max(0, min(fy, 1000)))
            if len(parts) > 2 and parts[2] in ("left", "right", "double"):
                api.mouse_click(parts[2])
            return {"ok": True, "message": ""}
        if action == "mouse_click":
            kind = arg.strip() or "left"
            if kind not in ("left", "right", "double"):
                raise ValueError("نوع الضغطة غير مدعوم.")
            self._central('app_control', f'mouse_click: {kind}')
            api.mouse_click(kind)
            return {"ok": True, "message": ""}
        if action == "scroll":
            self._central('app_control', 'scroll')
            api.scroll(max(-20, min(int(arg or 0), 20)))
            return {"ok": True, "message": ""}
        if action == "type_text":
            text = str(data.get("text", arg))[:MAX_TYPE]
            if not text:
                raise ValueError("النص فاضي.")
            self._central('app_control', f'type_text ({len(text)} chars)')
            api.type_text(text)
            return {"ok": True, "message": f"كتبت {len(text)} حرف على الكمبيوتر."}
        if action == "key_combo":
            c = self._combo(arg)
            self._central('app_control', f'key_combo: {c}')
            api.hotkey(KEY_COMBOS[c])
            return {"ok": True, "message": ""}
        if action == "clip_get":
            self._central('privacy_read', 'clip_get')
            t = api.clip_get()
            return {"ok": True, "message": t[:4000] if t else "الحافظة فاضية.", "data": {"text": t[:4000]}}
        if action == "clip_set":
            text = str(data.get("text", arg))[:4000]
            self._central('app_control', 'clip_set')
            api.clip_set(text)
            return {"ok": True, "message": "حطيت النص في حافظة الكمبيوتر."}
        if action == "macro_list":
            ms = self._macros()
            return {"ok": True, "message": ("الماكروهات: " + "، ".join(ms)) if ms else "مفيش ماكروهات محفوظة.", "data": {"macros": ms}}
        if action == "macro_save":
            name = str(data.get("name", arg)).strip()[:40]
            if not name:
                raise ValueError("اسم الماكرو فين؟")
            steps = self._clean_steps(data.get("steps"))
            ms = self._macros()
            if name not in ms and len(ms) >= MAX_MACROS:
                raise ValueError("وصلت للحد الأقصى من الماكروهات.")
            self._central('app_control', f'macro_save: {name}')
            ms[name] = steps
            self._save_macros(ms)
            return {"ok": True, "message": f"حفظت الماكرو «{name}» ({len(steps)} خطوات)."}
        if action == "macro_delete":
            ms = self._macros()
            if arg not in ms:
                return {"ok": False, "message": f"مفيش ماكرو اسمه «{arg}»."}
            self._central('app_control', f'macro_delete: {arg}')
            del ms[arg]
            self._save_macros(ms)
            return {"ok": True, "message": f"مسحت الماكرو «{arg}»."}
        if action == "macro_run":
            ms = self._macros()
            if arg not in ms:
                return {"ok": False, "message": f"مفيش ماكرو اسمه «{arg}»."}
            steps = self._clean_steps(ms[arg])
            # macro must not bypass the gate: each step re-checks via self.run(); this is an overall gate.
            self._central('app_control', f'macro_run: {arg}')  # بيتفحص تاني وقت التشغيل لو الملف اتعدّل يدويًا
            done = 0
            for st in steps:
                a, g = st["action"], st["arg"]
                if a == "wait":
                    self.sleep(int(g))
                else:
                    # Every effectful step, including key_combo, re-enters run()
                    # so Luna Gate is checked immediately before the OS call.
                    r = self.run(a, g)
                    if not r.get("ok"):
                        return {"ok": False, "message": f"الماكرو وقف عند «{a}»: {r.get('message', '')} (اتنفّذ {done} خطوات)."}
                done += 1
            return {"ok": True, "message": f"شغّلت الماكرو «{arg}» ({done} خطوات)."}
        return None

    def run(self, action: str, arg: str = "", confirm_token: str = "", data=None) -> dict:
        action = str(action or "").strip()
        arg = str(arg or "").strip()[:MAX_ARG]
        if action not in ALL_ACTIONS:
            raise ValueError("أمر غير مدعوم.")
        try:
            if action in MONITOR_ACTIONS | FILE_ACTIONS | INPUT_ACTIONS | CLIP_ACTIONS | MACRO_ACTIONS | CONFIRM_ACTIONS:
                return self._run_new(action, arg, confirm_token, data)
            if action in DANGEROUS_ACTIONS:
                if not self._consume(action, confirm_token):
                    return {"ok": False, "needs_confirm": True, "token": self._issue(action), "ttl": CONFIRM_TTL,
                            "message": f"تأكيد: {DANGEROUS_LABELS[action]}؟"}
                # البوابة المركزية مباشرة قبل التنفيذ الفعلي — رمز التأكيد المحلي لا يتجاوزها.
                self._central('app_control', f'power:{action}')
                self.api.power(action)
                extra = f" هيحصل بعد {POWER_DELAY} ثانية، ولو غيرت رأيك قول «الغي الإطفاء»." if action != "sleep" else ""
                return {"ok": True, "message": f"تمام، {DANGEROUS_LABELS[action]}.{extra}"}
            if action == "lock":
                self.api.lock()
                return {"ok": True, "message": "قفلت شاشة الكمبيوتر."}
            if action in ("volume_up", "volume_down"):
                times = 5
                if arg.isdigit():
                    times = max(1, min(int(arg) // 2 or 1, 25))
                self.api.key(action, times)
                return {"ok": True, "message": "رفعت صوت الكمبيوتر." if action == "volume_up" else "وطّيت صوت الكمبيوتر."}
            if action == "mute":
                self.api.key("mute")
                return {"ok": True, "message": "بدّلت كتم صوت الكمبيوتر."}
            if action in ("play_pause", "next", "prev"):
                self.api.key(action)
                return {"ok": True, "message": {"play_pause": "شغّلت/وقّفت الميديا على الكمبيوتر.", "next": "الميديا اللي بعدها.", "prev": "الميديا اللي قبلها."}[action]}
            if action == "open_app":
                if not arg:
                    raise ValueError("اسم التطبيق فين؟")
                self._central('app_control', f'open_app: {arg}')  # بوابة مركزية قبل التنفيذ
                ok, msg = self.api.launch_app(arg)
                return {"ok": bool(ok), "message": msg}
            if action == "open_url":
                self._central('browser', f'open_url: {arg[:120]}')  # بوابة مركزية قبل التنفيذ
                self.api.open_url(self._clean_url(arg))
                return {"ok": True, "message": "فتحت الموقع على الكمبيوتر."}
            if action == "screenshot":
                self._central('privacy_read', 'screenshot')
                raw = self.api.screenshot()
                return {"ok": True, "message": "دي شاشة الكمبيوتر دلوقتي.", "image": base64.b64encode(raw).decode("ascii"), "mime": "image/jpeg"}
            if action == "cancel_power":
                self.api.cancel_power()
                return {"ok": True, "message": "لغيت الإطفاء/إعادة التشغيل."}
        except PermissionDenied as exc:
            # رفض مركزي صريح — رسالة واضحة للمُرسل، لا التباس.
            return {"ok": False, "message": f"DENIED by central permissions: {exc}"}
        except (RuntimeError, OSError, ImportError) as exc:
            return {"ok": False, "message": str(exc)[:200]}
        raise ValueError("أمر غير مدعوم.")  # pragma: no cover
